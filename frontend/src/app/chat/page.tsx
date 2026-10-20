"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRequireAuth } from "@/lib/use-require-auth";
import { useToast } from "@/components/Toast";
import * as api from "@/lib/api";
import { TopNav } from "@/components/TopNav";
import { ChatSidebar } from "@/components/ChatSidebar";
import { MessageBubble } from "@/components/MessageBubble";
import { ExplanationPanel } from "@/components/ExplanationPanel";
import { AlertIcon, InfoIcon, LogoMark, SendIcon, SparkIcon, ChatIcon } from "@/components/icons";

interface SessionExtras {
  explanation: api.ExplanationRead;
  agent_trace: api.AgentTraceStepRead[] | null;
}

const SUGGESTIONS = [
  "How many annual leave days do employees get?",
  "What does our policy say about remote work?",
  "Summarize the onboarding checklist for new hires",
];

export default function ChatPage() {
  const { token, isLoading: authLoading } = useRequireAuth();
  const toast = useToast();

  const [conversations, setConversations] = useState<api.ConversationRead[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<api.MessageRead[]>([]);
  const [selectedMessageId, setSelectedMessageId] = useState<string | null>(null);
  const [extrasByMessageId, setExtrasByMessageId] = useState<Record<string, SessionExtras>>({});
  // LLM-written explanations (the Explain button) — fetched on demand,
  // cached per message so re-clicking never re-bills the model.
  const [llmByMessageId, setLlmByMessageId] = useState<Record<string, api.MessageExplanationRead>>({});
  const [explainingId, setExplainingId] = useState<string | null>(null);

  const [pipeline, setPipeline] = useState<"amm_rag" | "baseline">("amm_rag");
  const [queryText, setQueryText] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Mobile-only slide-in drawer for the conversation rail (md+ shows it static).
  const [railOpen, setRailOpen] = useState(false);

  const scrollRef = useRef<HTMLDivElement>(null);

  const refreshConversations = useCallback(async () => {
    if (!token) return;
    try {
      setConversations(await api.listConversations(token));
    } catch {
      // conversation list failing to refresh isn't fatal to the chat itself
    }
  }, [token]);

  useEffect(() => {
    // Fetch on mount/token-change; `refreshConversations` is also reused
    // after sending a message, so it can't be inlined as an effect-only closure.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (token) refreshConversations();
  }, [token, refreshConversations]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  async function handleSelectConversation(id: string) {
    if (!token) return;
    setRailOpen(false);
    setError(null);
    setSelectedMessageId(null);
    try {
      const detail = await api.getConversation(token, id);
      setActiveId(detail.id);
      setMessages(detail.messages);
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not load that conversation.");
    }
  }

  function handleNewChat() {
    setRailOpen(false);
    setActiveId(null);
    setMessages([]);
    setSelectedMessageId(null);
    setError(null);
  }

  async function handleDeleteConversation(id: string) {
    if (!token) return;
    const target = conversations.find((c) => c.id === id);
    const label = target?.title || "this conversation";
    if (!window.confirm(`Delete "${label}"? This cannot be undone.`)) return;

    try {
      await api.deleteConversation(token, id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (activeId === id) handleNewChat();
      toast("Conversation deleted", "success");
    } catch (err) {
      toast(
        err instanceof api.ApiError ? err.message : "Could not delete that conversation.",
        "error"
      );
    }
  }

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !queryText.trim() || isSending) return;

    const question = queryText.trim();
    setQueryText("");
    setError(null);
    setIsSending(true);

    // Optimistic user message so the thread feels responsive immediately.
    const optimisticUser: api.MessageRead = {
      id: `pending-${Date.now()}`,
      role: "user",
      content: question,
      citations: null,
      pipeline: null,
      confidence_score: null,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const res = await api.sendChatQuery(token, {
        query: question,
        conversation_id: activeId,
        pipeline,
      });
      setActiveId(res.conversation_id);
      setMessages((prev) => [...prev, res.message]);
      setSelectedMessageId(res.message.id);
      if (res.explanation) {
        setExtrasByMessageId((prev) => ({
          ...prev,
          [res.message.id]: { explanation: res.explanation!, agent_trace: res.agent_trace },
        }));
      }
      refreshConversations();
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not send that message. Try again.");
      // roll back the optimistic message on failure
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUser.id));
      setQueryText(question);
    } finally {
      setIsSending(false);
    }
  }

  async function handleExplain(messageId: string) {
    if (!token || explainingId === messageId || llmByMessageId[messageId]) return;
    setExplainingId(messageId);
    try {
      const result = await api.explainMessage(token, messageId);
      setLlmByMessageId((prev) => ({ ...prev, [messageId]: result }));
    } catch (err) {
      toast(
        err instanceof api.ApiError ? err.message : "Could not generate an explanation. Try again.",
        "error"
      );
    } finally {
      setExplainingId(null);
    }
  }

  if (authLoading || !token) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <span className="spinner" />
      </div>
    );
  }

  const selectedMessage = messages.find((m) => m.id === selectedMessageId) ?? null;
  const selectedExtras = selectedMessageId ? extrasByMessageId[selectedMessageId] : undefined;

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav onMenu={() => setRailOpen((open) => !open)} />
      <div className="flex flex-1 overflow-hidden">
        {/* Backdrop only exists while the mobile drawer is open; md+ shows the rail statically. */}
        {railOpen && (
          <div
            className="fixed inset-0 z-40 bg-ink/50 backdrop-blur-[2px] md:hidden"
            onClick={() => setRailOpen(false)}
            aria-hidden="true"
          />
        )}
        <div
          className={`fixed inset-y-0 left-0 z-50 flex shrink-0 transition-transform duration-200 ease-out md:static md:z-auto md:translate-x-0 ${
            railOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <ChatSidebar
            conversations={conversations}
            activeId={activeId}
            onSelect={handleSelectConversation}
            onNewChat={handleNewChat}
            onDelete={handleDeleteConversation}
          />
        </div>

        <main className="flex min-w-0 flex-1 flex-col overflow-hidden bg-paper">
          <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
            {messages.length === 0 ? (
              <div className="mx-auto flex max-w-2xl flex-col items-center pt-10 text-center animate-rise">
                <span className="rounded-2xl shadow-glow">
                  <LogoMark size={56} />
                </span>
                <h2 className="mt-5 bg-gradient-to-br from-ink via-ink to-accent bg-clip-text font-serif text-3xl font-semibold text-transparent">
                  Ask about your knowledge base
                </h2>
                <p className="mt-2.5 max-w-lg text-sm leading-relaxed text-ink-soft">
                  Answers come only from documents you have access to — with sources and a
                  confidence score attached to every response.
                </p>

                <div className="mt-7 grid w-full gap-2.5 sm:grid-cols-3">
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      onClick={() => setQueryText(s)}
                      className="card group px-3.5 py-3 text-left text-[13px] leading-snug text-ink-soft transition-all hover:-translate-y-0.5 hover:border-accent/50 hover:text-ink hover:shadow-pop"
                    >
                      <ChatIcon size={14} className="mb-1.5 text-accent transition-transform group-hover:scale-110" />
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="mx-auto flex max-w-2xl flex-col gap-4">
                {messages.map((m) => (
                  <MessageBubble
                    key={m.id}
                    message={m}
                    isSelected={m.id === selectedMessageId}
                    onSelect={() => setSelectedMessageId(m.id)}
                    onExplain={m.role === "assistant" ? () => handleExplain(m.id) : undefined}
                    explain={
                      m.role === "assistant"
                        ? {
                            isLoading: explainingId === m.id,
                            result: llmByMessageId[m.id],
                          }
                        : undefined
                    }
                  />
                ))}
                {isSending && (
                  <div
                    className="flex animate-rise items-center gap-2.5 text-ink-soft"
                    role="status"
                    aria-live="polite"
                  >
                    <span className="grid h-7 w-7 place-items-center rounded-lg bg-gradient-to-br from-accent to-mint text-white shadow-soft">
                      <SparkIcon size={13} />
                    </span>
                    <span className="flex items-end gap-1 pb-0.5">
                      <span className="thinking-dot h-1.5 w-1.5 rounded-full bg-accent" />
                      <span className="thinking-dot h-1.5 w-1.5 rounded-full bg-accent" />
                      <span className="thinking-dot h-1.5 w-1.5 rounded-full bg-accent" />
                    </span>
                    <span className="shimmer-text text-[13px] font-medium">
                      Searching your documents…
                    </span>
                  </div>
                )}
              </div>
            )}
          </div>

          {error && (
            <div className="mx-4 mb-2 flex items-start gap-2 rounded-xl bg-rust-soft px-3.5 py-2.5 text-sm text-rust sm:mx-6 animate-rise">
              <AlertIcon size={15} className="mt-0.5 shrink-0" />
              {error}
            </div>
          )}

          <div className="border-t border-line bg-surface/60 p-3 backdrop-blur-sm sm:p-4">
            <form onSubmit={handleSend} className="mx-auto max-w-2xl">
              <div className="flex items-end gap-2 rounded-2xl border border-line bg-surface p-2 pl-3 transition-all focus-within:border-accent/60 focus-within:ring-4 focus-within:ring-accent/10">
                <label htmlFor="pipeline" className="sr-only">
                  Pipeline
                </label>
                <select
                  id="pipeline"
                  value={pipeline}
                  onChange={(e) => setPipeline(e.target.value as "amm_rag" | "baseline")}
                  title="Answering pipeline"
                  className="select h-9 cursor-pointer rounded-xl border border-line bg-paper pl-2.5 text-xs font-semibold text-ink-soft transition-colors hover:border-line-strong"
                >
                  <option value="amm_rag">Adaptive</option>
                  <option value="baseline">Baseline</option>
                </select>

                <textarea
                  value={queryText}
                  onChange={(e) => setQueryText(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      handleSend(e);
                    }
                  }}
                  rows={1}
                  placeholder="Ask a question about your documents…"
                  className="max-h-40 flex-1 resize-none border-0 bg-transparent px-1 py-2 text-sm text-ink outline-none placeholder:text-ink-soft/70"
                />

                <button
                  type="submit"
                  disabled={isSending || !queryText.trim()}
                  aria-label="Send message"
                  className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-accent to-mint text-white shadow-glow transition-all hover:-translate-y-0.5 disabled:from-line-strong disabled:to-line-strong disabled:shadow-none disabled:hover:translate-y-0"
                >
                  {isSending ? (
                    <span className="h-4 w-4 animate-spin-slow rounded-full border-2 border-white/40 border-t-white" />
                  ) : (
                    <SendIcon size={16} />
                  )}
                </button>
              </div>

              <p className="mt-3 flex items-center justify-center gap-1.5 text-[11px] text-ink-soft/80">
                <InfoIcon size={12} />
                Enter to send · Shift+Enter for a new line · answers cite only accessible documents
              </p>
            </form>
          </div>
        </main>

        <aside className="hidden w-80 shrink-0 overflow-y-auto border-l border-line bg-paper p-4 lg:block">
          {selectedMessage && selectedMessage.role === "assistant" ? (
            selectedExtras ? (
              <ExplanationPanel explanation={selectedExtras.explanation} trace={selectedExtras.agent_trace} />
            ) : (
              <div className="card p-5 text-sm leading-relaxed text-ink-soft">
                <div className="flex items-center gap-2">
                  <span className="grid h-6 w-6 place-items-center rounded-lg bg-gradient-to-br from-accent to-mint text-white">
                    <InfoIcon size={13} />
                  </span>
                  <h3 className="text-[15px] font-semibold text-ink">Why this answer?</h3>
                </div>
                <p className="mt-2.5">
                  {selectedMessage.pipeline === "baseline"
                    ? "This answer used the baseline pipeline, which doesn't verify evidence or compute a confidence score."
                    : "Full explanation details are only available for answers generated in this session."}
                </p>
              </div>
            )
          ) : (
            <div className="card border-dashed p-6 text-center">
              <span className="mx-auto grid h-10 w-10 place-items-center rounded-xl bg-paper text-ink-soft">
                <SparkIcon size={18} />
              </span>
              <p className="mt-3 text-[13px] leading-relaxed text-ink-soft">
                Select an answer to inspect its sources, confidence, and reasoning.
              </p>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
