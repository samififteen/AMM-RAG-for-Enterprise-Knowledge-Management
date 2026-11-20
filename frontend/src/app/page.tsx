"use client";

import Link from "next/link";
import { useAuth } from "@/lib/auth-context";
import { CountUp } from "@/components/CountUp";
import { spotlight } from "@/lib/spotlight";
import { AnswerPreview } from "@/components/landing/AnswerPreview";
import { Marquee } from "@/components/landing/Marquee";
import { PipelineFlow } from "@/components/landing/PipelineFlow";
import { Reveal } from "@/components/landing/Reveal";
import {
  ArrowRightIcon,
  BarsIcon,
  ChatIcon,
  CheckIcon,
  EyeIcon,
  FileIcon,
  FilesIcon,
  LockIcon,
  LogoMark,
  NetworkIcon,
  SendIcon,
  ShieldIcon,
  SparkIcon,
  UsersIcon,
} from "@/components/icons";

const STATS = [
  { value: 7, suffix: "", label: "specialist agents", hint: "one routed graph" },
  { value: 6, suffix: "", label: "document formats", hint: "plus OCR for scans" },
  { value: 6, suffix: "", label: "access roles", hint: "enforced at retrieval" },
  { value: 161, suffix: "", label: "tests passing", hint: "real Postgres + Qdrant" },
];

const PILLARS = [
  {
    icon: LockIcon,
    title: "Scoped",
    body: "Role-based access and per-document grants are applied inside the vector query. Evidence a user may not see is never retrieved, let alone cited.",
  },
  {
    icon: ShieldIcon,
    title: "Verified",
    body: "Every answer carries a confidence score computed from retrieval strength, source agreement, coverage and numeric contradictions between documents.",
  },
  {
    icon: EyeIcon,
    title: "Explainable",
    body: "Citations with page, slide and sheet locations, plus a per-agent execution trace — so an answer can be checked, not just believed.",
  },
];

const FEATURES = [
  {
    icon: FilesIcon,
    title: "Multimodal ingestion",
    body: "PDF, Word, PowerPoint, Excel, text and images are extracted with their provenance intact — page, slide, sheet and section. Scanned pages fall back to OCR automatically.",
    tag: "PyMuPDF · python-docx · Tesseract",
  },
  {
    icon: NetworkIcon,
    title: "Adaptive retrieval",
    body: "A modality filter narrows the search to the evidence types a question actually needs, and a medium-confidence result triggers a real second pass with a wider top-k.",
    tag: "Qdrant · sentence-transformers",
  },
  {
    icon: ChatIcon,
    title: "Grounded answers",
    body: "Only medium and high confidence queries reach the language model. Low confidence routes to a safe fallback that never asks a model to guess.",
    tag: "LangGraph · provider-agnostic LLM",
  },
  {
    icon: ShieldIcon,
    title: "Confidence-aware verification",
    body: "The score is a formula over measurable signals — mean retrieval score, dispersion-based agreement, distinct-document quality and evidence coverage.",
    tag: "auditable · tunable weights",
  },
  {
    icon: SparkIcon,
    title: "Contradiction detection",
    body: "Numeric claims are compared across documents. When two sources disagree on the same figure, the answer says so instead of silently picking one.",
    tag: "deterministic · regression tested",
  },
  {
    icon: UsersIcon,
    title: "Admin & analytics",
    body: "Roles, per-document grants, user management and usage analytics — most-queried documents, modality mix and per-agent latency — from one dashboard.",
    tag: "RBAC · audit logs",
  },
];

const STACK = [
  { group: "Frontend", items: ["Next.js 16", "React 19", "TypeScript", "Tailwind CSS"] },
  { group: "Backend", items: ["FastAPI", "Pydantic", "SQLAlchemy", "Alembic"] },
  { group: "Retrieval", items: ["LangGraph", "Qdrant", "bge-small-en-v1.5", "Ollama / OpenAI / Gemini"] },
  { group: "Operations", items: ["PostgreSQL 16", "Docker Compose", "pytest suite", "Evaluation harness"] },
];

const FORMATS = ["PDF", "Word · DOCX", "PowerPoint · PPTX", "Excel · XLSX", "Markdown", "Plain text", "Scanned pages", "Images · OCR"];

function AuthActions({ large = false }: { large?: boolean }) {
  const { token, isLoading } = useAuth();
  const authed = !isLoading && Boolean(token);
  const size = large ? "px-6 py-3.5 text-[15px]" : "px-4 py-2.5 text-[13px]";

  if (authed) {
    return (
      <Link href="/chat" className={`btn btn-primary ${size}`}>
        Open workspace
        <ArrowRightIcon size={large ? 16 : 14} />
      </Link>
    );
  }

  return (
    <>
      <Link
        href="/login"
        className={`btn border border-rail-line bg-white/[0.04] text-rail-text hover:border-white/25 hover:bg-white/[0.09] ${size}`}
      >
        Sign in
      </Link>
      <Link href="/register" className={`btn btn-primary ${size}`}>
        Create account
        <ArrowRightIcon size={large ? 16 : 14} />
      </Link>
    </>
  );
}

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-paper">
      {/* ------------------------------------------------------------- nav */}
      <header className="sticky top-0 z-50 border-b border-rail-line bg-rail/85 text-rail-text backdrop-blur-md">
        <div className="mx-auto flex h-16 w-full max-w-6xl items-center gap-4 px-5 sm:px-8">
          <Link href="/" className="flex items-center gap-2.5 transition-opacity hover:opacity-85">
            <LogoMark size={27} />
            <span className="text-[15px] font-semibold tracking-tight">
              AMM<span className="text-mint">·</span>RAG
            </span>
          </Link>

          <nav className="ml-6 hidden items-center gap-1 md:flex">
            {[
              { href: "#overview", label: "Overview" },
              { href: "#how-it-works", label: "How it works" },
              { href: "#features", label: "Features" },
              { href: "#stack", label: "Stack" },
            ].map((link) => (
              <a
                key={link.href}
                href={link.href}
                className="rounded-lg px-3 py-1.5 text-[13px] font-medium text-rail-soft transition-colors hover:bg-white/[0.05] hover:text-rail-text"
              >
                {link.label}
              </a>
            ))}
          </nav>

          <div className="ml-auto flex items-center gap-2">
            <AuthActions />
          </div>
        </div>
      </header>

      <main className="flex-1">
        {/* ----------------------------------------------------------- hero */}
        <section className="relative overflow-hidden bg-gradient-to-b from-rail via-rail to-rail-2 text-rail-text">
          <div className="grid-fade pointer-events-none absolute inset-0" aria-hidden="true" />
          <div
            className="aurora -right-24 -top-40 h-[520px] w-[520px]"
            style={{ background: "radial-gradient(circle, rgba(67,197,154,0.55), transparent 65%)" }}
            aria-hidden="true"
          />
          <div
            className="aurora -bottom-56 -left-32 h-[440px] w-[440px]"
            style={{
              background: "radial-gradient(circle, rgba(47,111,98,0.75), transparent 65%)",
              animationDelay: "-6s",
            }}
            aria-hidden="true"
          />

          <div className="relative mx-auto grid w-full max-w-6xl gap-14 px-5 py-16 sm:px-8 sm:py-20 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:gap-12 lg:py-24">
            <div className="animate-rise">
              <span className="pill border border-rail-line bg-white/[0.06] text-rail-soft">
                <span className="h-1.5 w-1.5 rounded-full bg-mint" />
                Adaptive multi-agent multimodal RAG
              </span>

              <h1 className="mt-5 font-serif text-[38px] font-semibold leading-[1.06] tracking-tight sm:text-[52px] lg:text-[56px]">
                Ask your company&apos;s documents.
                <br />
                <span className="grad-text">Trust the answer.</span>
              </h1>

              <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-rail-soft sm:text-base">
                AMM-RAG turns PDFs, decks, spreadsheets, images and scanned paperwork into one
                searchable enterprise knowledge base — then answers natural-language questions with
                page-level citations, an honest confidence score, and the reasoning behind it.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3">
                <AuthActions large />
              </div>

              <div className="mt-7 flex flex-wrap items-center gap-x-5 gap-y-2 text-[12.5px] text-rail-soft">
                {[
                  "Answers grounded in your evidence",
                  "Access scoped per user",
                  "No answer invented when evidence is weak",
                ].map((item) => (
                  <span key={item} className="flex items-center gap-1.5">
                    <CheckIcon size={13} className="text-mint" />
                    {item}
                  </span>
                ))}
              </div>
            </div>

            <div className="animate-fade lg:pl-4">
              <AnswerPreview />
            </div>
          </div>

          <div className="edge-glow relative h-px w-full" aria-hidden="true" />
        </section>

        {/* ---------------------------------------------------------- stats */}
        <section className="border-b border-line bg-surface">
          <div className="mx-auto grid w-full max-w-6xl grid-cols-2 gap-x-6 gap-y-8 px-5 py-10 sm:px-8 lg:grid-cols-4">
            {STATS.map((stat, i) => (
              <Reveal key={stat.label} delay={i * 70}>
                <div className="flex flex-col">
                  <span className="font-serif text-[32px] font-semibold leading-none tracking-tight text-ink">
                    <CountUp value={stat.value} />
                    {stat.suffix}
                  </span>
                  <span className="mt-1.5 text-[13px] font-medium text-ink">{stat.label}</span>
                  <span className="mt-0.5 text-[11.5px] text-ink-soft">{stat.hint}</span>
                </div>
              </Reveal>
            ))}
          </div>
        </section>

        {/* ------------------------------------------------------- overview */}
        <section id="overview" className="mx-auto w-full max-w-6xl scroll-mt-20 px-5 py-20 sm:px-8">
          <Reveal>
            <p className="eyebrow">What this project is</p>
            <div className="mt-4 grid gap-8 lg:grid-cols-[1.1fr_0.9fr] lg:gap-14">
              <div>
                <h2 className="max-w-xl font-serif text-[30px] font-semibold leading-[1.15] tracking-tight text-ink sm:text-[36px]">
                  Enterprise knowledge scattered across formats, answered in one place.
                </h2>
                <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-ink-soft">
                  Organizations store what they know in policy PDFs, board decks, spreadsheets,
                  wiki exports and scanned paperwork. Keyword search cannot answer a plain
                  question across all of it — and a general chatbot either hallucinates, ignores
                  who is allowed to see what, or cannot justify its reply.
                </p>
                <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-soft">
                  AMM-RAG is a full-stack system built to close that gap: a FastAPI and LangGraph
                  backend with PostgreSQL and Qdrant, and a Next.js workspace where teams upload
                  documents, ask questions, compare pipelines and inspect exactly why an answer
                  was produced.
                </p>

                <div className="mt-7 flex flex-wrap gap-2">
                  {["Retrieval-augmented", "Multi-agent", "Multimodal", "Permission-aware", "Explainable"].map(
                    (tag) => (
                      <span key={tag} className="pill border border-line bg-surface text-ink-soft">
                        {tag}
                      </span>
                    )
                  )}
                </div>
              </div>

              <div className="grid gap-4">
                {PILLARS.map((p, i) => {
                  const Icon = p.icon;
                  return (
                    <Reveal key={p.title} delay={i * 80}>
                      <div className="card spotlight-card flex gap-4 p-5" {...spotlight()}>
                        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent">
                          <Icon size={18} />
                        </span>
                        <div>
                          <h3 className="text-[15px] font-semibold tracking-tight text-ink">
                            {p.title}
                          </h3>
                          <p className="mt-1 text-[13px] leading-relaxed text-ink-soft">{p.body}</p>
                        </div>
                      </div>
                    </Reveal>
                  );
                })}
              </div>
            </div>
          </Reveal>
        </section>

        {/* --------------------------------------------------- how it works */}
        <section
          id="how-it-works"
          className="scroll-mt-20 border-y border-line bg-surface py-20"
        >
          <div className="mx-auto w-full max-w-6xl px-5 sm:px-8">
            <Reveal>
              <p className="eyebrow">How it works</p>
              <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
                <h2 className="max-w-2xl font-serif text-[30px] font-semibold leading-[1.15] tracking-tight text-ink sm:text-[36px]">
                  Seven agents. One routed answer.
                </h2>
                <p className="max-w-sm text-[14px] leading-relaxed text-ink-soft">
                  An explicit LangGraph state graph — not a fixed chain. Confidence decides what
                  happens next, and that path is reported back to you.
                </p>
              </div>
            </Reveal>

            <div className="mt-12">
              <Reveal>
                <PipelineFlow />
              </Reveal>
            </div>
          </div>
        </section>

        {/* ------------------------------------------------------- features */}
        <section id="features" className="mx-auto w-full max-w-6xl scroll-mt-20 px-5 py-20 sm:px-8">
          <Reveal>
            <p className="eyebrow">What&apos;s involved</p>
            <h2 className="mt-4 max-w-2xl font-serif text-[30px] font-semibold leading-[1.15] tracking-tight text-ink sm:text-[36px]">
              Everything between an upload and a defensible answer.
            </h2>
          </Reveal>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f, i) => {
              const Icon = f.icon;
              return (
                <Reveal key={f.title} delay={(i % 3) * 80}>
                  <div
                    className="card spotlight-card group flex h-full flex-col p-5 transition-transform duration-300 hover:-translate-y-1"
                    {...spotlight()}
                  >
                    <span className="grid h-10 w-10 place-items-center rounded-xl border border-line bg-paper text-accent">
                      <Icon size={18} />
                    </span>
                    <h3 className="mt-4 text-[15px] font-semibold tracking-tight text-ink">
                      {f.title}
                    </h3>
                    <p className="mt-1.5 flex-1 text-[13px] leading-relaxed text-ink-soft">
                      {f.body}
                    </p>
                    <p className="mt-4 border-t border-line pt-3 font-mono text-[10.5px] uppercase tracking-wider text-ink-soft/80">
                      {f.tag}
                    </p>
                  </div>
                </Reveal>
              );
            })}
          </div>

          {/* Formats marquee */}
          <Reveal className="mt-14">
            <div className="rounded-2xl border border-line bg-surface py-4 shadow-soft">
              <p className="mb-3 px-5 text-center text-[11.5px] font-semibold uppercase tracking-[0.14em] text-ink-soft">
                One knowledge base, every format your company already uses
              </p>
              <Marquee>
                {FORMATS.map((format) => (
                  <span
                    key={format}
                    className="inline-flex items-center gap-2 whitespace-nowrap rounded-xl border border-line bg-paper px-3.5 py-2 text-[12.5px] font-medium text-ink"
                  >
                    <FileIcon size={13} className="text-accent" />
                    {format}
                  </span>
                ))}
              </Marquee>
            </div>
          </Reveal>
        </section>

        {/* ---------------------------------------------------------- stack */}
        <section id="stack" className="scroll-mt-20 border-y border-line bg-surface py-20">
          <div className="mx-auto w-full max-w-6xl px-5 sm:px-8">
            <Reveal>
              <p className="eyebrow">Technology</p>
              <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
                <h2 className="max-w-2xl font-serif text-[30px] font-semibold leading-[1.15] tracking-tight text-ink sm:text-[36px]">
                  A stack chosen for what the problem actually needs.
                </h2>
                <p className="max-w-sm text-[14px] leading-relaxed text-ink-soft">
                  LangGraph for an inspectable graph, Qdrant for payload-filtered vector search,
                  and a provider-agnostic LLM layer so the model is a configuration choice.
                </p>
              </div>
            </Reveal>

            <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {STACK.map((group, i) => (
                <Reveal key={group.group} delay={i * 70}>
                  <div className="h-full rounded-2xl border border-line bg-paper/60 p-5">
                    <h3 className="flex items-center gap-2 text-[13px] font-semibold text-ink">
                      <BarsIcon size={14} className="text-accent" />
                      {group.group}
                    </h3>
                    <ul className="mt-3 flex flex-col gap-2">
                      {group.items.map((item) => (
                        <li
                          key={item}
                          className="flex items-start gap-2 text-[12.5px] leading-relaxed text-ink-soft"
                        >
                          <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-mint" />
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                </Reveal>
              ))}
            </div>

            <Reveal className="mt-8">
              <div className="flex flex-col gap-3 rounded-2xl border border-line bg-surface p-5 sm:flex-row sm:items-center">
                <SendIcon size={17} className="shrink-0 text-accent" />
                <p className="text-[13px] leading-relaxed text-ink-soft">
                  An evaluation harness ships with it: eight questions, five sample documents, and
                  a baseline-vs-proposed report where every metric is labelled{" "}
                  <span className="font-semibold text-ink">real</span> or{" "}
                  <span className="font-semibold text-ink">proxy</span> rather than glossed over.
                </p>
              </div>
            </Reveal>
          </div>
        </section>

        {/* ------------------------------------------------------------ cta */}
        <section className="mx-auto w-full max-w-6xl px-5 py-20 sm:px-8">
          <Reveal>
            <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-rail via-rail to-rail-2 px-6 py-14 text-center text-rail-text shadow-pop sm:px-12">
              <div className="grid-fade pointer-events-none absolute inset-0" aria-hidden="true" />
              <div
                className="aurora -right-20 -top-32 h-[320px] w-[320px]"
                style={{
                  background: "radial-gradient(circle, rgba(67,197,154,0.5), transparent 65%)",
                }}
                aria-hidden="true"
              />
              <div className="relative mx-auto max-w-2xl">
                <p className="eyebrow text-mint">Start with one document</p>
                <h2 className="mt-3 font-serif text-[30px] font-semibold leading-[1.12] tracking-tight sm:text-[38px]">
                  Bring your documents.
                  <br />
                  Get answers you can defend.
                </h2>
                <p className="mx-auto mt-4 max-w-lg text-[14px] leading-relaxed text-rail-soft">
                  Create an account, upload a PDF or a spreadsheet, and ask it something. Every
                  answer comes back with sources, confidence and a trace.
                </p>
                <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
                  <AuthActions large />
                </div>
                <p className="mt-5 text-[11.5px] text-rail-soft/75">
                  New accounts start as Employee — an admin can widen access afterwards.
                </p>
              </div>
            </div>
          </Reveal>
        </section>
      </main>

      {/* ---------------------------------------------------------- footer */}
      <footer className="border-t border-line bg-surface">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-5 px-5 py-8 sm:flex-row sm:items-center sm:px-8">
          <div className="flex items-center gap-2.5">
            <LogoMark size={22} />
            <span className="text-[13px] font-semibold tracking-tight text-ink">
              AMM<span className="text-accent">·</span>RAG
            </span>
          </div>
          <p className="max-w-md text-[11.5px] leading-relaxed text-ink-soft">
            Adaptive multi-agent multimodal RAG for enterprise knowledge management —
            confidence-aware verification, explainable retrieval.
          </p>
          <div className="flex items-center gap-4 text-[12px] font-medium text-ink-soft sm:ml-auto">
            <a href="#overview" className="transition-colors hover:text-ink">
              Overview
            </a>
            <Link href="/login" className="transition-colors hover:text-ink">
              Sign in
            </Link>
            <Link href="/register" className="transition-colors hover:text-ink">
              Create account
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
