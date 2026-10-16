"use client";

import type { ReactNode } from "react";
import { LogoMark, CheckIcon, SparkIcon, ShieldIcon, FilesIcon } from "@/components/icons";

const FEATURES = [
  { icon: FilesIcon, title: "Every format, one knowledge base", body: "PDFs, Office docs, images, and text — extracted, chunked, and embedded automatically." },
  { icon: ShieldIcon, title: "Confidence-aware verification", body: "A multi-agent pipeline checks the evidence behind every answer and scores how much to trust it." },
  { icon: SparkIcon, title: "Answers you can trace", body: "Each response cites its sources with page-level locations, so verification takes one glance." },
];

/**
 * Shared split-screen shell for the auth pages: branded dark panel on the
 * left, form column on the right. Collapses to the form alone on small screens.
 */
export function AuthShell({ children }: { children: ReactNode }) {
  return (
    <main className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      {/* Brand panel */}
      <section className="glow-field relative hidden flex-col justify-between bg-gradient-to-b from-rail to-rail-2 p-10 text-rail-text lg:flex">
        <div className="grid-fade pointer-events-none absolute inset-0" aria-hidden="true" />

        <div className="flex items-center gap-2.5">
          <LogoMark size={30} />
          <span className="text-base font-semibold tracking-tight">
            AMM<span className="text-mint">·</span>RAG
          </span>
        </div>

        <div className="relative max-w-md">
          <p className="eyebrow text-mint">Enterprise knowledge management</p>
          <h1 className="mt-3 text-4xl font-semibold leading-[1.12] tracking-tight">
            Ask your documents.
            <br />
            <span className="grad-text">Trust the answer.</span>
          </h1>
          <p className="mt-4 text-[15px] leading-relaxed text-rail-soft">
            Adaptive multi-agent retrieval with confidence-aware verification — built for teams
            that need answers they can cite.
          </p>

          <ul className="mt-8 flex flex-col gap-4">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <li key={f.title} className="flex gap-3.5">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl border border-rail-line bg-white/[0.06] text-mint">
                    <Icon size={16} />
                  </span>
                  <div>
                    <p className="text-sm font-semibold text-rail-text">{f.title}</p>
                    <p className="mt-0.5 text-[13px] leading-relaxed text-rail-soft">{f.body}</p>
                  </div>
                </li>
              );
            })}
          </ul>
        </div>

        <p className="flex items-center gap-1.5 text-xs text-rail-soft/80">
          <CheckIcon size={13} className="text-mint" />
          Access is scoped per user — you only ever search documents you&apos;re allowed to see.
        </p>
      </section>

      {/* Form column */}
      <section className="flex items-center justify-center bg-paper px-5 py-10 sm:px-10">
        <div className="w-full max-w-sm animate-rise">{children}</div>
      </section>
    </main>
  );
}
