"use client";

import { useEffect, useRef, useState } from "react";
import type { MessageRead } from "@/lib/api";
import { CitationList } from "@/components/CitationList";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { useToast } from "@/components/Toast";
import { CheckIcon, CopyIcon, SparkIcon } from "@/components/icons";

export function MessageBubble({
  message,
  isSelected,
  onSelect,
}: {
  message: MessageRead;
  isSelected: boolean;
  onSelect: () => void;
}) {
  const toast = useToast();
  const [copied, setCopied] = useState(false);
  const resetTimer = useRef<number | null>(null);

  useEffect(
    () => () => {
      if (resetTimer.current) window.clearTimeout(resetTimer.current);
    },
    []
  );

  const isUser = message.role === "user";

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      toast("Answer copied to clipboard", "success");
      if (resetTimer.current) window.clearTimeout(resetTimer.current);
      resetTimer.current = window.setTimeout(() => setCopied(false), 2200);
    } catch {
      // Clipboard access can be blocked (insecure context, permissions).
      toast("Could not copy — clipboard access was blocked by the browser.", "error");
    }
  }

  if (isUser) {
    return (
      <div className="flex animate-rise justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-md bg-gradient-to-br from-accent to-mint px-4 py-2.5 text-sm leading-relaxed text-white shadow-glow">
          <p className="whitespace-pre-wrap">{message.content}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex animate-rise justify-start">
      {/* The card itself is clickable for convenience, but every action inside
          it is a real button so keyboard users aren't trapped in a nested
          <button>-inside-<button>. */}
      <div
        onClick={onSelect}
        className={`group w-full max-w-2xl cursor-pointer rounded-2xl rounded-bl-md border bg-surface p-4 text-left shadow-card transition-all ${
          isSelected
            ? "border-accent/60 ring-2 ring-accent/20"
            : "border-line hover:border-line-strong hover:shadow-pop"
        }`}
      >
        <div className="mb-2.5 flex items-center gap-2">
          <span className="grid h-6 w-6 place-items-center rounded-lg bg-gradient-to-br from-accent to-mint text-white">
            <SparkIcon size={13} />
          </span>
          <span className="text-[13px] font-semibold text-ink">AMM·RAG</span>
          {message.pipeline && (
            <span className="pill bg-paper text-ink-soft">
              {message.pipeline === "baseline" ? "Baseline" : "Adaptive"}
            </span>
          )}

          <div className="ml-auto flex items-center gap-1.5">
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                handleCopy();
              }}
              title="Copy this answer"
              className="flex items-center gap-1 rounded-lg px-1.5 py-1 text-[11px] font-medium text-ink-soft opacity-0 transition-all hover:bg-paper hover:text-ink focus-visible:opacity-100 group-hover:opacity-100"
            >
              {copied ? <CheckIcon size={12} className="text-accent" /> : <CopyIcon size={12} />}
              {copied ? "Copied" : "Copy"}
            </button>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onSelect();
              }}
              aria-pressed={isSelected}
              className={`rounded-lg px-1.5 py-1 text-[11px] font-medium transition-all ${
                isSelected
                  ? "bg-accent-soft text-accent opacity-100"
                  : "text-accent opacity-0 hover:bg-paper focus-visible:opacity-100 group-hover:opacity-100"
              }`}
            >
              {isSelected ? "Explained →" : "Explain"}
            </button>
          </div>
        </div>

        <p className="whitespace-pre-wrap text-sm leading-relaxed text-ink">{message.content}</p>

        {message.confidence_score != null && (
          <div className="mt-3">
            <ConfidenceBadge
              quality={
                message.confidence_score >= 0.85
                  ? "high"
                  : message.confidence_score >= 0.65
                    ? "medium"
                    : "low"
              }
              score={message.confidence_score}
            />
          </div>
        )}

        {message.citations && <CitationList citations={message.citations} />}
      </div>
    </div>
  );
}
