"use client";

import { CheckIcon, NetworkIcon, ShieldIcon, SparkIcon } from "@/components/icons";

type Step = {
  n: string;
  title: string;
  body: string;
  meta: string;
  branch?: boolean;
};

const STEPS: Step[] = [
  {
    n: "01",
    title: "Query understanding",
    body: "A fast rule-based classifier works out what is being asked and which modalities it needs.",
    meta: "intent · entities · modality",
  },
  {
    n: "02",
    title: "Modality selection",
    body: "Detected modalities are mapped onto stored chunk types and turned into a vector filter.",
    meta: "text · tables · slides · scans",
  },
  {
    n: "03",
    title: "Authorization context",
    body: "The caller's role and document grants become an explicit, inspectable graph step.",
    meta: "role · grants · scope",
  },
  {
    n: "04",
    title: "Adaptive retrieval",
    body: "A modality-filtered Qdrant search scoped by permissions — never a post-filter of unauthorized evidence.",
    meta: "vector search · top-k",
  },
  {
    n: "05",
    title: "Evidence verification",
    body: "Confidence is computed from measurable signals, not from asking the model to rate itself.",
    meta: "score · agreement · coverage · conflict",
  },
  {
    n: "06",
    title: "Response generation",
    body: "High or medium confidence produces an answer grounded in the retrieved evidence, with citations.",
    meta: "grounded · cited",
    branch: true,
  },
  {
    n: "07",
    title: "Explainability",
    body: "Confidence, evidence quality, strategy and the full agent trace are returned with the answer.",
    meta: "why this answer?",
  },
];

const ROUTES = [
  { label: "High confidence", action: "Answer, cited", tone: "text-accent bg-accent-soft" },
  { label: "Medium, first pass", action: "Retry wider top-k", tone: "text-amber bg-amber-soft" },
  { label: "Low confidence", action: "Safe fallback — LLM never called", tone: "text-rust bg-rust-soft" },
];

/**
 * The agent graph rendered as a vertical flow with an explicit confidence
 * routing card — the one structural thing that separates this pipeline from
 * a linear RAG chain, shown rather than claimed.
 */
export function PipelineFlow() {
  return (
    <div className="grid gap-8 lg:grid-cols-[1.15fr_0.85fr] lg:gap-12">
      <ol className="relative">
        <span
          aria-hidden="true"
          className="absolute bottom-4 left-[19px] top-4 w-px bg-gradient-to-b from-mint/60 via-line-strong to-line-strong"
        />
        {STEPS.map((step) => (
          <li key={step.n} className="relative flex gap-4 pb-5 last:pb-0">
            <span className="relative z-10 grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-line bg-surface text-[11px] font-bold text-accent shadow-soft">
              {step.n}
            </span>
            <div className="min-w-0 pt-0.5">
              <div className="flex flex-wrap items-baseline gap-x-2.5 gap-y-1">
                <h3 className="text-[15px] font-semibold tracking-tight text-ink">{step.title}</h3>
                <span className="font-mono text-[10px] uppercase tracking-wider text-ink-soft/80">
                  {step.meta}
                </span>
              </div>
              <p className="mt-1 max-w-lg text-[13px] leading-relaxed text-ink-soft">{step.body}</p>
              {step.branch && (
                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  <span className="pill bg-amber-soft text-amber">retry on medium</span>
                  <span className="pill bg-rust-soft text-rust">fallback on low</span>
                </div>
              )}
            </div>
          </li>
        ))}
      </ol>

      {/* Routing explainer */}
      <div className="lg:sticky lg:top-24 lg:self-start">
        <div className="card spotlight-card overflow-hidden" data-accent="mint">
          <div className="border-b border-line bg-paper/60 px-5 py-4">
            <p className="eyebrow flex items-center gap-1.5">
              <NetworkIcon size={13} className="text-accent" />
              Conditional routing
            </p>
            <p className="mt-1.5 text-[13px] leading-relaxed text-ink-soft">
              A compiled LangGraph state graph reads the verification result and picks the next
              edge — the execution path itself becomes part of the explanation.
            </p>
          </div>
          <ul className="flex flex-col divide-y divide-line">
            {ROUTES.map((route) => (
              <li key={route.label} className="flex items-center gap-3 px-5 py-3">
                <span className={`h-2 w-2 shrink-0 rounded-full ${route.tone.split(" ")[1]}`} />
                <span className="text-[12.5px] font-medium text-ink">{route.label}</span>
                <span className="ml-auto text-right text-[11.5px] text-ink-soft">{route.action}</span>
              </li>
            ))}
          </ul>
          <div className="flex items-start gap-2.5 border-t border-line bg-accent-soft/50 px-5 py-3.5">
            <ShieldIcon size={14} className="mt-0.5 shrink-0 text-accent" />
            <p className="text-[11.5px] leading-relaxed text-ink-soft">
              Permissions are applied <em className="not-italic font-semibold text-ink">inside</em>{" "}
              the vector query, so unauthorized chunks never reach the model at all.
            </p>
          </div>
        </div>

        <div className="mt-4 flex items-center gap-2.5 rounded-xl border border-line bg-surface px-4 py-3 shadow-soft">
          <SparkIcon size={15} className="shrink-0 text-mint" />
          <p className="text-[12px] leading-relaxed text-ink-soft">
            Two pipelines ship side by side: <span className="font-semibold text-ink">amm_rag</span>{" "}
            and a plain <span className="font-semibold text-ink">baseline</span>, for direct
            comparison.
          </p>
          <CheckIcon size={14} className="ml-auto shrink-0 text-accent" />
        </div>
      </div>
    </div>
  );
}
