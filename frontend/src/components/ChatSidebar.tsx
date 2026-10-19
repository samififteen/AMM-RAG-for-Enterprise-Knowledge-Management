"use client";

import type { ConversationRead } from "@/lib/api";
import { PlusIcon, ChatIcon, TrashIcon } from "@/components/icons";

export function ChatSidebar({
  conversations,
  activeId,
  onSelect,
  onNewChat,
  onDelete,
}: {
  conversations: ConversationRead[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  onDelete: (id: string) => void;
}) {
  return (
    <aside className="rail-scroll flex w-64 shrink-0 flex-col border-r border-rail-line bg-gradient-to-b from-rail to-rail-2 text-rail-text">
      <div className="p-3">
        <button onClick={onNewChat} className="btn btn-primary w-full px-3">
          <PlusIcon size={15} />
          New chat
        </button>
      </div>

      <nav className="rail-scroll flex-1 overflow-y-auto px-2 pb-3">
        <p className="eyebrow px-2 pb-2 pt-1 text-rail-soft/70">Conversations</p>
        {conversations.length === 0 && (
          <p className="px-2 py-4 text-[13px] leading-relaxed text-rail-soft">
            Nothing here yet — ask your first question below.
          </p>
        )}
        <ul className="flex flex-col gap-0.5">
          {conversations.map((c) => {
            const active = c.id === activeId;
            return (
              <li key={c.id} className="group relative">
                <button
                  onClick={() => onSelect(c.id)}
                  className={`relative flex w-full items-center gap-2 truncate rounded-lg py-2 pl-2.5 pr-8 text-left text-[13px] transition-all ${
                    active
                      ? "bg-mint/15 text-white"
                      : "text-rail-soft hover:bg-white/[0.06] hover:text-rail-text"
                  }`}
                >
                  {active && (
                    <span className="absolute left-0 top-1/2 h-4 w-[3px] -translate-y-1/2 rounded-r-full bg-mint" />
                  )}
                  <ChatIcon size={13} className={active ? "text-mint" : "opacity-60"} />
                  <span className="truncate">{c.title || "Untitled conversation"}</span>
                </button>
                {/* Reveal on hover/focus so the rail stays quiet until it's
                    needed; pr-8 on the row above keeps it off the title. */}
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(c.id);
                  }}
                  title="Delete conversation"
                  aria-label={`Delete conversation: ${c.title || "Untitled conversation"}`}
                  className="absolute right-1 top-1/2 grid h-6 w-6 -translate-y-1/2 place-items-center rounded-md text-rail-soft opacity-0 transition-all hover:bg-white/10 hover:text-rust focus-visible:opacity-100 group-hover:opacity-100"
                >
                  <TrashIcon size={13} />
                </button>
              </li>
            );
          })}
        </ul>
      </nav>
    </aside>
  );
}
