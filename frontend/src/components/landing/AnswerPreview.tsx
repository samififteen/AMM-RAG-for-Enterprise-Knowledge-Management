"use client";

import { CheckIcon, FileIcon, LogoMark, ShieldIcon, SparkIcon } from "@/components/icons";
import { CountUp } from "@/components/CountUp";

const SIGNALS = [
  { label: "Retrieval score", value: 0.91, display: "0.91" },
  { label: "Source agreement", value: 0.78, display: "0.78" },
  { label: "Coverage", value: 0.83, display: "0.83" },
];

const TRACE = [
  { agent: "Query understanding", detail: "policy lookup · text" },
  { agent: "Adaptive retrieval", detail: "12 chunks · 2 attempts" },
  { agent: "Evidence verification", detail: "0.62 after conflict penalty" },
];

/**
 * A mock of the actual chat screen — question, grounded answer, citations and
 * the confidence signals behind it — so the landing page shows the product's
 * central idea (a defensible answer) instead of describing it in the abstract.
 */
export function AnswerPreview() {
  return (
    <div className="relative">
      {/* Floating accents */}
      <span className="float-slow absolute -right-3 -top-4 z-20 hidden items-center gap-1.5 rounded-xl border border-line bg-surface px-3 py-2 text-[11px] font-semibold text-ink shadow-pop sm:flex">
        <SparkIcon size={13} className="text-accent" />
        7 agents ran
      </span>
      <span className="float-slower absolute -bottom-5 -left-4 z-20 hidden items-center gap-1.5 rounded-xl border border-line bg-surface px-3 py-2 text-[11px] font-semibold text-ink shadow-pop sm:flex">
        <ShieldIcon size={13} className="text-accent" />
        Access filtered in-query
      </span>

      <div className="overflow-hidden rounded-2xl border border-white/10 bg-paper shadow-[0_30px_80px_-30px_rgba(0,0,0,0.75)]">
        {/* Window chrome */}
        <div className="flex items-center gap-2 border-b border-line bg-surface/80 px-3.5 py-2.5">
          <LogoMark size={18} />
          <span className="text-[11.5px] font-semibold tracking-tight text-ink">
            AMM<span className="text-accent">·</span>RAG
          </span>
          <span className="ml-2 hidden items-center gap-1 rounded-full bg-accent-soft px-2 py-0.5 text-[9.5px] font-bold uppercase tracking-wider text-accent sm:flex">
            amm_rag
          </span>
          <span className="ml-auto flex items-center gap-1.5 text-[10px] font-medium text-ink-soft">
            <span className="h-1.5 w-1.5 rounded-full bg-mint" />
            high confidence
          </span>
        </div>

        <div className="flex flex-col gap-3 p-3.5 sm:p-4">
          {/* Question */}
          <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-rail px-3.5 py-2.5 text-[12.5px] leading-relaxed text-rail-text">
            How many annual leave days do we get, and did the policy change this year?
          </div>

          {/* Answer */}
          <div className="rounded-2xl rounded-tl-md border border-line bg-surface p-3.5 shadow-soft">
            <p className="text-[12.5px] leading-relaxed text-ink">
              Employees receive <strong className="font-semibold">20 days</strong> of paid annual
              leave per year. Note: the 2024 finance memo states 24 days — the two sources
              conflict, so treat this figure with caution.
            </p>

            <div className="mt-3 flex flex-wrap gap-1.5">
              {[
                { file: "HR_Handbook.pdf", page: "p. 12" },
                { file: "Finance_Memo_2024.pdf", page: "p. 3" },
              ].map((c) => (
                <span
                  key={c.file}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-paper px-2 py-1 text-[10.5px] font-medium text-ink-soft"
                >
                  <FileIcon size={11} className="text-accent" />
                  {c.file}
                  <span className="text-ink-soft/70">{c.page}</span>
                </span>
              ))}
            </div>

            {/* Confidence signals */}
            <div className="mt-3.5 rounded-xl border border-line bg-paper/70 p-2.5">
              <div className="flex items-center justify-between">
                <span className="text-[9.5px] font-bold uppercase tracking-[0.12em] text-ink-soft">
                  Why this answer?
                </span>
                <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[10px] font-bold text-accent">
                  <CountUp value={0.62} decimals={2} />
                </span>
              </div>
              <div className="mt-2 flex flex-col gap-1.5">
                {SIGNALS.map((s) => (
                  <div key={s.label}>
                    <div className="flex items-center justify-between text-[10px] text-ink-soft">
                      <span>{s.label}</span>
                      <span className="font-mono">{s.display}</span>
                    </div>
                    <div className="mt-0.5 h-1 overflow-hidden rounded-full bg-line">
                      <div
                        className="h-full rounded-full grad-blade"
                        style={{ width: `${s.value * 100}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Agent trace */}
          <ul className="flex flex-col gap-1">
            {TRACE.map((t) => (
              <li
                key={t.agent}
                className="flex items-center gap-2 text-[10.5px] text-ink-soft"
              >
                <CheckIcon size={11} className="shrink-0 text-mint" />
                <span className="font-medium text-ink">{t.agent}</span>
                <span className="ml-auto font-mono text-[10px]">{t.detail}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
