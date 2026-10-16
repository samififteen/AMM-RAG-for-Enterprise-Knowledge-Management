import type { AgentTraceStepRead, ExplanationRead } from "@/lib/api";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { AlertIcon, CheckIcon, SparkIcon } from "@/components/icons";

const STATUS: Record<string, { dot: string; chip: string; Icon: typeof CheckIcon }> = {
  completed: { dot: "bg-mint", chip: "bg-accent-soft text-accent", Icon: CheckIcon },
  failed: { dot: "bg-rust", chip: "bg-rust-soft text-rust", Icon: AlertIcon },
};

function StatTile({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-paper px-3 py-2.5">
      <dt className="eyebrow">{label}</dt>
      <dd className="mt-1 text-[13px] font-semibold leading-snug text-ink">{value}</dd>
    </div>
  );
}

export function ExplanationPanel({
  explanation,
  trace,
}: {
  explanation: ExplanationRead;
  trace: AgentTraceStepRead[] | null;
}) {
  return (
    <div className="flex animate-rise flex-col gap-5">
      <div className="card p-4">
        <div className="flex items-center gap-2">
          <span className="grid h-6 w-6 place-items-center rounded-lg bg-gradient-to-br from-accent to-mint text-white">
            <SparkIcon size={13} />
          </span>
          <h3 className="text-[15px] font-semibold text-ink">Why this answer?</h3>
        </div>
        <div className="mt-3">
          <ConfidenceBadge quality={explanation.evidence_quality} score={explanation.confidence_score} />
        </div>
        <p className="mt-3 rounded-xl border-l-[3px] border-mint bg-paper px-3 py-2.5 text-[13px] leading-relaxed text-ink-soft">
          {explanation.verification_reason}
        </p>
      </div>

      <div className="card p-4">
        <p className="eyebrow">Retrieval details</p>
        <dl className="mt-2.5 grid grid-cols-2 gap-2">
          <StatTile label="Intent" value={explanation.intent ?? "—"} />
          <StatTile label="Strategy" value={explanation.retrieval_strategy} />
          <StatTile label="Attempts" value={explanation.retrieval_attempts} />
          <StatTile label="Modalities" value={explanation.modalities_searched.join(", ") || "—"} />
          <div className="col-span-2 rounded-xl border border-line bg-paper px-3 py-2.5">
            <dt className="eyebrow">Evidence</dt>
            <dd className="mt-1 text-[13px] font-semibold text-ink">
              {explanation.num_supporting_sources} chunk(s) from {explanation.distinct_documents} document(s)
            </dd>
          </div>
        </dl>

        {explanation.contradictions.length > 0 && (
          <div className="mt-3 flex items-start gap-2 rounded-xl bg-rust-soft px-3 py-2.5 text-[13px] text-rust">
            <AlertIcon size={15} className="mt-0.5 shrink-0" />
            <span>
              <span className="font-semibold">Contradictions detected:</span>{" "}
              {explanation.contradictions.join("; ")}
            </span>
          </div>
        )}
      </div>

      {trace && trace.length > 0 && (
        <div className="card p-4">
          <p className="eyebrow">Agent execution</p>
          <ol className="mt-3 flex flex-col">
            {trace.map((step, i) => {
              const style = STATUS[step.status] ?? { dot: "bg-ink-soft", chip: "bg-paper text-ink-soft", Icon: CheckIcon };
              const Icon = style.Icon;
              const last = i === trace.length - 1;
              return (
                <li key={i} className="relative flex gap-3 pb-4 last:pb-0">
                  {!last && <span className="absolute left-[9px] top-5 h-full w-px bg-line" />}
                  <span className={`relative z-10 mt-0.5 grid h-[19px] w-[19px] shrink-0 place-items-center rounded-full ring-2 ring-surface ${style.dot} text-white`}>
                    <Icon size={11} strokeWidth={2.6} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="truncate text-[13px] font-semibold text-ink">{step.agent}</span>
                      <span className="pill bg-paper text-ink-soft tabular-nums">{step.latency_ms}ms</span>
                    </div>
                    <p className="mt-0.5 text-xs leading-relaxed text-ink-soft">{step.summary}</p>
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      )}
    </div>
  );
}
