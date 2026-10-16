import type { MessageRead } from "@/lib/api";
import { CitationList } from "@/components/CitationList";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { SparkIcon } from "@/components/icons";

export function MessageBubble({
  message,
  isSelected,
  onSelect,
}: {
  message: MessageRead;
  isSelected: boolean;
  onSelect: () => void;
}) {
  const isUser = message.role === "user";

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
      <button
        onClick={onSelect}
        aria-pressed={isSelected}
        className={`group w-full max-w-2xl rounded-2xl rounded-bl-md border bg-surface p-4 text-left shadow-card transition-all ${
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
          <span
            className={`ml-auto text-[11px] font-medium text-accent opacity-0 transition-opacity group-hover:opacity-100 ${
              isSelected ? "opacity-100" : ""
            }`}
          >
            {isSelected ? "Explained →" : "Explain"}
          </span>
        </div>

        <p className="whitespace-pre-wrap text-sm leading-relaxed text-ink">{message.content}</p>

        {message.confidence_score != null && (
          <div className="mt-3">
            <ConfidenceBadge
              quality={
                message.confidence_score >= 0.85 ? "high" : message.confidence_score >= 0.65 ? "medium" : "low"
              }
              score={message.confidence_score}
            />
          </div>
        )}

        {message.citations && <CitationList citations={message.citations} />}
      </button>
    </div>
  );
}
