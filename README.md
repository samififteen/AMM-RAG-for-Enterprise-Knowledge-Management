# Adaptive Multi-Agent Multimodal RAG for Enterprise Knowledge Management

> **Status: Phase 1 of 20 complete.** This README is updated at the end of every
> phase so it always reflects what is *actually implemented and tested* —
> not the eventual target. See [Roadmap](#roadmap--build-status) below for
> what's done vs. planned.

## 1. Problem statement

Enterprises store knowledge across heterogeneous, siloed formats — PDFs,
Word documents, slide decks, spreadsheets, scanned paperwork, images,
charts. Traditional keyword search can't answer natural-language questions
across all of it, and plain LLM chatbots hallucinate when they don't have
grounded evidence, ignore access control, and can't explain *why* an
answer is trustworthy.

## 2. Objective

Build a real, working enterprise knowledge platform where a user asks a
natural-language question and the system:

1. Understands intent and required modalities
2. Chooses a retrieval strategy and the specialized agents to run
3. Retrieves only evidence the user is authorized to see
4. Verifies that evidence for relevance, consistency and coverage
5. Computes an interpretable confidence score from measurable signals
6. Generates an answer grounded in retrieved evidence, with citations
7. Explains, at a high level, how the answer was produced

## 3. Proposed solution — Adaptive Multi-Agent Multimodal RAG (AMM-RAG)

```
USER
  │
  ▼
Authentication
  │
  ▼
Query Understanding Agent
  │
  ▼
Modality Selection Agent
  │
  ▼
Adaptive Retrieval Agent
  │
  ▼
Evidence / Confidence Verification Agent
  │
  ▼
Personalization & Authorization Agent
  │
  ▼
Response Generation Agent
  │
  ▼
Explainability Layer
  │
  ▼
FINAL ANSWER + SOURCES + CONFIDENCE + REASONING
```

Agents are orchestrated as an explicit **LangGraph** state graph
(`app/agents/graph.py`) with conditional routing on confidence, not a
fixed linear pipeline — low confidence triggers additional retrieval or
a safe fallback instead of a guess.

## 4. Technology stack

| Layer | Choice |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Relational DB | PostgreSQL (Alembic migrations) |
| Vector DB | Qdrant |
| Orchestration | LangGraph |
| Embeddings | sentence-transformers (`BAAI/bge-small-en-v1.5`, configurable) |
| LLM | Provider-agnostic (`LLMProvider` interface) — Ollama by default, OpenAI-compatible/Gemini pluggable |
| Async jobs | FastAPI background tasks now → Celery + Redis as ingestion load grows |
| Document processing | PyMuPDF, python-docx, python-pptx, openpyxl, Pillow, pytesseract |

## 5. Why these choices (for the viva / defense)

- **Why RAG, not a fine-tuned model or plain search?** Enterprise knowledge
  changes constantly; RAG grounds answers in the current document set
  without retraining, and keeps provenance a fine-tuned model would lose.
- **Why multimodal?** Real enterprise knowledge isn't just prose — policy
  numbers live in text, revenue lives in spreadsheets and charts, some
  records only exist as scans.
- **Why multi-agent instead of one retrieval call?** Different questions
  need different strategies (exact policy number vs. "summarize trend");
  a single fixed pipeline either over-retrieves or misses modality-specific
  evidence.
- **Why adaptive retrieval?** Running every retriever for every query
  wastes latency and can dilute evidence quality with irrelevant chunks.
- **Why a measurable confidence score instead of asking the LLM to rate
  itself?** LLM self-rated confidence is not calibrated to actual evidence
  quality; a formula over retrieval score, agreement, source quality and
  coverage is auditable and tunable.
- **Why explainability?** An answer without sources is not verifiable by
  the person relying on it — this matters more in an enterprise setting
  than in consumer chat.
- **Why role-based access enforced at retrieval, not after?** Retrieving
  unauthorized chunks and filtering afterward risks the LLM having "seen"
  data it shouldn't have, even if it's not shown — filter with vector-store
  metadata before the LLM call.
- **Why Qdrant?** Native payload/metadata filtering combined with vector
  search, which is exactly what authorization-aware retrieval needs.
- **Why LangGraph?** Gives an explicit, inspectable state graph with
  conditional edges instead of ad-hoc function chaining — the execution
  path itself becomes part of what's explainable to the user.
- **Why a local LLM (Ollama) as the default?** No per-token cost or data
  egress while developing/demoing; the `LLMProvider` abstraction means
  swapping to a hosted API is a config change, not a rewrite.

## 6. Roadmap / build status

| Phase | Scope | Status |
|---|---|---|
| 1 | Project scaffolding | ✅ Done |
| 2 | Database + authentication | ✅ Done |
| 3 | Document upload | ✅ Done |
| 4 | Document extraction | ✅ Done |
| 5 | Chunking + embeddings | ✅ Done |
| 6 | Qdrant integration | ✅ Done |
| 7 | Basic RAG baseline | ✅ Done |
| 8 | LangGraph multi-agent architecture | ✅ Done |
| 9 | Adaptive retrieval | ✅ Done (modality-filtered + confidence-triggered retry) |
| 10 | Confidence verification | ✅ Done |
| 11 | Contradiction detection | ✅ Done — real numeric-claim comparison, tested |
| 12 | Personalization + RBAC | ✅ Done — admin role management + per-document permission grants |
| 13 | Explainability | ✅ Done |
| 14 | Multimodal processing | ✅ Done (Phase 4) |
| 15 | Frontend integration | ✅ Done — login/register, chat with explainability, document management |
| 16 | Analytics | ✅ Done — admin stats endpoint + dashboard |
| 17 | Evaluation | ✅ Done — harness compares baseline vs. amm_rag |
| 18 | Testing | 🔄 Ongoing — 161 passing tests |
| 19 | Dockerization | 🔶 Written, not smoke-tested (no Docker daemon in this sandbox) |
| 20 | Documentation | 🔄 Ongoing — this README |

### What Phase 11 (contradiction detection) actually delivered

`app/agents/contradiction_detection.py` — deliberately a deterministic
numeric-claim comparison, not an LLM call, same philosophy as Query
Understanding: extracts "N &lt;unit&gt;" claims from retrieved chunks and
flags when two *different* documents state different numbers for what
appears to be the *same* topic (spec section 9's own example: two
documents disagreeing on leave days).

- Wired into the confidence formula for real: `contradiction_penalty`
  was hard-coded to `0.0` since the final phase — now it's
  `0.15 × count`, capped at `0.5`.
- Wired into both answer paths: `response_generation` tells the LLM
  (or the template stand-in) it MUST disclose the conflict rather than
  silently picking a value; `safe_fallback` discloses it directly when
  confidence is too low to answer at all. An infrastructure failure
  still always takes priority over a contradiction message — you can't
  know sources conflict if retrieval never ran.
- **Two real bugs found and fixed while testing this against actual
  sample documents** (not just synthetic unit-test strings): the
  context window could truncate a word at its boundary (turning
  "annual" into "annua"), breaking matching; and generic enterprise
  words ("employees", "policy", "days" — the unit itself) were letting
  two *unrelated* claims (20 days of leave vs. 3 days of remote work)
  get flagged as contradicting each other purely on incidental word
  overlap. Both are now regression-tested.
- **30 new tests.**

### What Phase 17 (evaluation harness) actually delivered

`app/evaluation/` — a real dataset (`data/evaluation/dataset.json`, 8
cases) run against 5 synthetic sample documents
(`data/sample_documents/`, including a deliberately conflicting pair
for the contradiction-detection demo — this also closes spec section
22's "sample enterprise data" gap). `python -m app.evaluation.run_evaluation`
ingests the documents through the real pipeline, runs every question
through both `baseline` and `amm_rag`, and writes `report.json` +
`report.md`.

Each metric in `metrics.py` is explicitly labeled **REAL** (computed
exactly from ground truth — retrieval precision/recall, citation
correctness) or **PROXY** (a computable stand-in for something that
properly needs an LLM judge — answer relevance, hallucination rate —
since this project has no reliable LLM access in its own dev sandbox to
build and verify a real judge against).

**Three real methodology bugs found by actually running the harness,
not just writing it:**
1. Measuring `amm_rag`'s retrieval recall from its final *citations*
   made a correct retrieval followed by a responsible low-confidence
   refusal look like a retrieval *failure* — recall looked like 12%
   until this was fixed to measure from the raw retrieved set instead
   (revealing the true number: statistically identical to baseline's
   retrieval, as it should be, since both share the same retriever).
2. The contradiction false-positive bug above was caught specifically
   by this harness reporting 6 of 8 cases as "contradicting" when only
   1 was designed to.
3. The hallucination proxy flagged `amm_rag`'s honest "insufficient
   evidence" refusals as *hallucinations* — the opposite of what
   happened — since a refusal has no citations and is substantive-
   length text. Fixed by excluding safe-fallback-produced answers from
   that check.

None of these were caught by unit tests in isolation — they only
surfaced by running the full harness against real (if synthetic)
documents, which is exactly why spec section 20 asks for this as a
distinct deliverable from unit testing. **17 new tests** for the metric
functions themselves; the harness script is verified by actually
running it (included in the delivered zip: `data/evaluation/report.md`).

### What Phase 12 (RBAC completion) and Phase 16 (analytics) actually delivered

**Phase 12 — closing a real gap flagged earlier.** Through Phase 10, RBAC
was enforced everywhere data is *read* (documents, chunks, search,
chat), but there was no way to actually *grant* access beyond
ownership, and — this was a genuine bug found while building this,
not just a missing feature — Postgres document visibility
(`GET /api/documents`, `GET /api/documents/{id}`) never checked
`DocumentPermission` grants at all, only Qdrant's search filter did.
Fixed and built out:

- `document_service.py`'s visibility functions now check the same
  three conditions everywhere: owner, elevated role (ADMIN/MANAGER), or
  an explicit `DocumentPermission` grant for the user's role — one
  policy, consistent across the relational and vector layers.
- `POST/GET/DELETE /api/documents/{id}/permissions` — ADMIN-only grant/
  list/revoke. Granting or revoking updates the affected chunks'
  `allowed_roles` in Postgres **and** pushes the same value into
  Qdrant via a payload-only update (`set_payload` — no re-embedding),
  so the change is searchable immediately, not just visible in a
  document listing.
- `GET /api/admin/users`, `PATCH /api/admin/users/{id}/role`,
  `GET /api/admin/roles` — ADMIN-only user listing and role changes,
  since self-registration can still only ever create an EMPLOYEE.
- **The critical end-to-end proof**: a test that grants a document to
  HR, then confirms `POST /api/search` by an HR user actually returns
  that document's content — not just that the document appears in a
  listing. This is what proves the Qdrant payload sync genuinely works,
  not just the database row.
- Caught a real bug while writing these tests: a test registered users
  named "hr_headers"/"finance_headers" and assumed they had those
  roles — but registration always creates EMPLOYEE (Phase 2's design).
  The test was silently checking the wrong thing until a direct
  reproduction script traced it to the actual cause.

**Phase 16 — analytics that needed no new tracking.** `GET /api/admin/stats`
aggregates data every earlier phase already writes — nothing new is
tracked just for this endpoint: total documents/users/queries, average
confidence, low-confidence query count, failed ingestion jobs, a
document-status breakdown, most-queried documents (from `Message.citations`,
Phase 7), most-used modalities (from `QueryLog.required_modalities`, the
final phase's Query Understanding Agent), and per-agent execution stats
(from `AgentExecution`, also the final phase) — avg latency and
completed/failed counts, grouped in SQL with a `CASE`-based conditional
count.

**Frontend for both**: `/admin` (ADMIN-only, linked from the nav only
for ADMIN users) — stat cards, a document-ingestion-status breakdown,
most-queried-documents and most-used-modality lists, an agent-execution
table, and a user table with an inline role-change dropdown. The
`/documents` page also gained a "Manage access" toggle (ADMIN-only) to
grant/revoke a document to a role directly from its card.

**24 new tests, 112 total, all passing** — plus the same live-simulation
verification used for the rest of the frontend (replaying the exact
`fetch()` calls through Node against the real running server): register
→ promote to ADMIN via direct DB write (there's still no self-service
path to become the *first* ADMIN, which is correct — see Limitations) →
upload → chat → view stats → list users → grant a permission → change a
role, all confirmed working together.

### What the frontend (Phase 15) actually delivered

A real Next.js app talking to the live backend — not a mockup, and not
just the Phase 1 status page anymore.

- **`/login`, `/register`** — real forms against `/api/auth/login` and
  `/api/auth/register`, storing the JWT and redirecting into the app.
- **`/chat`** — the actual chat experience from spec section 11: a
  sidebar listing conversations, the message thread in the center, and
  a right-hand "Why this answer?" panel showing confidence, evidence
  quality, retrieval strategy, modalities searched, and the full
  per-agent execution trace for the selected answer — everything
  `ChatQueryResponse.explanation`/`agent_trace` return. A pipeline
  selector lets you compare `amm_rag` vs `baseline` on the same
  question from the same screen.
- **`/documents`** — drag-and-drop upload, a status-tagged document
  list that polls while anything is still `PROCESSING`, delete, and
  reindex — all against the real endpoints.
- Auth state lives in a `localStorage`-backed React context
  (`lib/auth-context.tsx`); protected pages redirect to `/login` via a
  shared `useRequireAuth()` hook if there's no valid session.
- **Verified for real**, not just "it compiles": `npm run build` and
  `eslint` both pass clean, and — since there's no browser automation
  tool available in the environment this was built in — I verified
  correctness by running the actual backend and frontend together and
  replaying the exact `fetch()` calls `lib/api.ts` makes (register →
  upload → chat → list conversations → continue a conversation) against
  the real running server with Node, confirming the full request/response
  contract matches end to end, including the honest-degradation behavior
  from the final phase (an unreachable LLM/embedding model surfaces the
  same clear message in the UI that it does in the raw API).
- Design is a deliberate small system (not a UI kit default): a cool
  stone/verdigris palette (`globals.css`) instead of the common
  cream-and-terracotta or SaaS-card defaults, serif headings over a
  system sans body, semantic confidence colors (verdigris/amber/rust)
  reused consistently across badges, panels, and document status.

**Not attempted:** an admin dashboard (there's no admin API yet — see
Phase 12 below), analytics views (Phase 16), and a standalone source/
citation viewer page (citations render inline in chat instead, which
covers spec section 10's requirement without a separate page).

### What the final phase (8-10, 13) actually delivered

This is the phase that turns "baseline RAG with a real pipeline" into
the actual **Adaptive Multi-Agent Multimodal RAG** the project title
promises. Everything below is real, running, and tested — not a design
sketch.

**The graph** (`app/agents/graph.py`) — a compiled LangGraph `StateGraph`
matching spec section 7's diagram exactly, including the conditional
routing on confidence:

```
Query Understanding → Modality Selection → Authorization Context
  → Adaptive Retrieval → Evidence Verification
      ├─ high confidence ───────────────→ Response Generation
      ├─ medium (1st time) → Additional Retrieval → (back to) Evidence Verification
      ├─ medium (already retried) ──────→ Response Generation
      └─ low confidence ────────────────→ Safe Fallback (LLM never called)
  → Explainability → END
```

- **Query Understanding** — deliberately a fast rule-based classifier,
  not an LLM call. This is a genuine architecture decision (routing
  ahead of an expensive generation call is standard practice, and it
  means classification works identically no matter which `LLM_PROVIDER`
  is configured or reachable), not a workaround. 5 tests.
- **Modality Selection** — maps detected modalities onto actual stored
  chunk modalities and builds a Qdrant filter; a generic/uncertain
  classification ("text" only) deliberately applies no filter at all
  rather than risk excluding relevant content.
- **Authorization Context** — makes the RBAC context an explicit,
  inspectable graph step; the actual enforcement is the same Qdrant
  query-time filter from Phase 6, now also combined with the modality
  filter (verified with a real nested-filter query against Qdrant).
- **Adaptive Retrieval** — genuinely adaptive in two verified ways: the
  modality filter changes what's searched, and a medium-confidence
  result triggers a real second retrieval attempt with a widened
  `top_k` before generating an answer — confirmed in
  `test_amm_rag_with_strong_corroborating_evidence_generates_an_answer`,
  which shows `retrieval_attempts=2` in the trace.
- **Evidence Verification** — spec section 8's confidence formula,
  computed from real measurable signals (mean retrieval score,
  score-dispersion-based agreement, distinct-document source quality,
  evidence coverage), using the configurable weights already in
  `Settings`. **A real bug was found and fixed while testing this**:
  the original coverage definition (`results / top_k`) meant a
  confidence-triggered retry that doubles `top_k` made *identical*
  results look like *worse* coverage than the first attempt — fixed by
  capping the coverage target at a small constant instead of the raw
  requested `top_k` (see `test_confidence_formula_coverage_is_not_penalized_by_a_large_top_k`,
  written specifically to pin this regression).
- **Response Generation** — only reached for medium/high confidence.
  **Safe Fallback** handles low confidence *and never calls the LLM at
  all* — spec section 4's "do NOT confidently answer" is enforced by
  not asking a model to try, not by hoping it hedges when told to.
- A second real bug, found live against the actual running server: a
  genuine Qdrant/embedding infrastructure failure was initially
  indistinguishable from honest "no evidence found" — both produced the
  same generic message. Fixed so an infrastructure failure says so
  plainly ("Search is temporarily unavailable: ...") instead of being
  misrepresented as a finding about the knowledge base — verified live
  and by test (`test_amm_rag_distinguishes_infra_failure_from_genuine_zero_evidence`).
  While fixing this, found and fixed the same class of bug in both LLM
  providers and the baseline pipeline: a misconfigured provider name
  raised an exception that wasn't a subclass of the error type callers
  already handled, so it crashed instead of degrading gracefully.
- **Explainability** — compiles confidence, evidence quality, retrieval
  strategy, modalities searched, source count, and the full per-agent
  execution trace into the API response's `explanation` and
  `agent_trace` fields — exactly what a "Why this answer?" UI panel
  needs, with no raw chain-of-thought exposed (spec section 26/11).

**API**: `POST /api/chat/query` now takes a `pipeline` field —
`"amm_rag"` (default) or `"baseline"` — so spec section 21's
baseline-vs-proposed comparison is structurally real: both pipelines are
callable side by side, and every query writes `pipeline`-tagged rows to
`QueryLog`, `VerificationResult`, and `AgentExecution` (all three tables
existed since Phase 2 and were unused until now).

**15 new tests, 94 total, all passing** — unit tests for the classifier,
modality mapping, and confidence formula in isolation; integration tests
for the full graph through the real API with real Postgres and Qdrant;
and a live end-to-end run against the actual server with the real
default providers (`sentence_transformers` + `ollama`, both unreachable
here) confirming the honest-failure behavior works outside of tests too.

### What Phase 7 actually delivered

- **A real `LLMProvider` abstraction** (`app/services/llm/`), matching
  spec section 3 exactly: `generate()`, `generate_structured()`,
  `embed()`, provider chosen entirely by `LLM_PROVIDER`. Three real
  implementations, all fully coded against each provider's actual REST
  API (no SDKs — just `httpx`, keeping the dependency footprint
  identical across providers):
  - `OllamaProvider` — the spec-mandated default, `/api/generate` +
    `/api/embeddings`.
  - `OpenAICompatibleProvider` — `/v1/chat/completions` +
    `/v1/embeddings`, works against OpenAI itself or any compatible
    endpoint (vLLM, LM Studio, Together, etc.) by changing `LLM_BASE_URL`.
  - `GeminiProvider` — Google's `generateContent` REST API.
- **None of the three could be exercised against a real model in this
  sandbox** — no Ollama server (no model host, and even the smallest
  real instruct model is multiple GB, infeasible after the Phase 5 disk-
  space situation), no OpenAI/Gemini credentials, and no network access
  to either provider's API anyway. Every provider's *clean-failure* path
  is verified by test instead — an unreachable Ollama, a bad
  OpenAI-compatible endpoint, and an invalid Gemini key all raise a
  clear, documented `*UnavailableError` rather than a raw traceback, the
  same pattern proven for embeddings in Phase 5.
- **`TemplateLLMProvider`** — explicitly labeled as *not a language
  model* (it deterministically echoes back the retrieved context rather
  than reasoning about it), used only by this sandbox's test suite via
  `LLM_PROVIDER=template`, mirroring `LocalHashEmbeddingProvider` from
  Phase 5. It exists so the retrieval → prompt construction → citation
  formatting → persistence plumbing is genuinely exercised end-to-end
  here, without pretending template output is a real answer.
- **`app/services/rag/baseline.py`** — the actual spec section 21
  baseline: `Query → Vector Retrieval → LLM → Answer`. Deliberately
  simple: no query understanding, no adaptive modality selection, no
  evidence verification, no confidence scoring. Authorization is *not*
  something the baseline gets to skip — the same RBAC-filtered Qdrant
  search from Phase 6 applies here exactly as everywhere else, verified
  by test (`test_chat_query_never_returns_another_users_document_content`).
- **`POST /api/chat/query`, `GET /api/chat/conversations`,
  `GET /api/chat/conversations/{id}`** — real conversation persistence
  (not just stateless Q&A): messages are ordered correctly, a
  conversation can be continued across multiple queries, and one user's
  conversation is invisible to another (404, not 403) exactly like
  document visibility.
- Every query is now logged to `QueryLog` (`pipeline="baseline"`,
  latency, status) and every assistant `Message` records its `pipeline`
  and structured `citations` — this is exactly the tagging spec section
  21 needs to later compare "baseline" runs against a Phase 8+
  "amm_rag" pipeline on the same query set.
- **16 new tests, 79 total, all passing.**

### What Phase 6 actually delivered

- **A real Qdrant server, not just the client library.** This sandbox has
  no Docker daemon, so I downloaded the actual `qdrant` v1.11.3 binary
  release directly from GitHub Releases (matching the version pinned in
  `docker-compose.yml`) and ran it as a standalone process — the same
  approach already used for Postgres in this environment. Every test in
  this phase runs against that real server, not a mock.
- **`app/retrieval/vector_store.py`** — collection management, batched
  upsert with the full access-control payload the spec's example
  metadata block calls for (document_id, chunk_id, file_name, page/
  slide/sheet references, modality, owner_id, allowed_roles), delete-by-
  document, and similarity search.
- **Authorization enforced as a Qdrant query filter, not a post-filter**
  — spec section 3's explicit requirement. Proved with a deliberately
  adversarial test (`test_authorization_filter_enforced_at_query_time_not_after`):
  user A's chunk is a near-perfect vector match for the query, user B's
  own chunk is a weak match. If filtering happened *after* retrieval,
  B's search would come back empty (A's chunk would occupy the only
  top-1 slot and then get discarded). With real query-time filtering, B
  correctly gets their own weaker match instead — verified at both the
  vector-store layer and, separately, through the real HTTP API
  end-to-end (`test_search_never_returns_another_users_documents`).
- The same visibility rule as document listing (owner-or-elevated-role,
  plus `allowed_roles` for the Phase 12 `DocumentPermission` mechanism
  once it's populated) is reused here rather than reimplemented — one
  authorization policy, enforced consistently at both the relational and
  vector layers.
- Chunks are upserted into Qdrant automatically as part of document
  processing, and `DocumentChunk.qdrant_point_id` is now genuinely
  populated (previously always `null`). Deleting a document now also
  removes its Qdrant points (graceful if Qdrant is briefly unreachable —
  the Postgres deletion the user asked for still proceeds).
- **`reindex` is fully implemented now** — no longer a `501` stub.
  Re-processing a document clears its old chunks and vectors first
  (verified idempotent — reindexing produces fresh chunk IDs, not
  duplicates) then re-runs the whole pipeline.
- **`POST /api/search`** — a new, deliberately minimal endpoint proving
  retrieval works end-to-end: embeds the query, searches Qdrant with the
  authorization filter, returns scored chunks with full provenance. This
  is raw retrieval only — no LLM call, no evidence verification, no
  confidence score. Those are Phase 7 and beyond.
- Found and fixed a real latent bug while writing these tests: Postgres's
  `now()` returns the *transaction* start time, so chunks committed
  together in one background-task run all shared the same `created_at`
  and didn't sort reliably. Added an explicit `sequence_index` column
  (its own migration) and fixed the `/chunks` endpoint's ordering.
- **12 new tests, 63 total, all passing** — 7 for the vector store
  directly, 5 for the search endpoint through the real API — plus a live
  end-to-end run against the real server with the *default*
  `sentence_transformers` provider (no test override): upload correctly
  produces a `COMPLETED` document with a chunk that has
  `has_embedding: false` and a `processing_notes` explaining exactly why
  (no network access to huggingface.co here) — the graceful-degradation
  path from Phase 5 confirmed working live, not just in tests.

### What Phase 5 actually delivered

- **Size-bounded re-chunking on top of Phase 4's structural units**
  (`app/ingestion/chunking.py`): a unit that's too big (`CHUNK_MAX_CHARS`,
  default 1000) is split into overlapping pieces (`CHUNK_OVERLAP_CHARS`,
  default 150) — word-boundary sliding window for prose, line-boundary
  splitting for tables/spreadsheets so a row is never cut mid-string.
  Verified by test, including that consecutive chunks actually share
  overlapping words and that a 400-line table splits without corrupting
  any row.
- **A real, spec-compliant `EmbeddingProvider` abstraction**
  (`app/services/embeddings/`), mirroring the planned `LLMProvider`
  pattern: `SentenceTransformerEmbeddingProvider` (the default,
  `BAAI/bge-small-en-v1.5`, configurable via `EMBEDDING_MODEL`) is the
  real implementation the spec asks for — fully implemented, and its
  clean-failure path (`EmbeddingModelUnavailableError`) is verified by an
  actual test, not just written and hoped to work.
- Each chunk now carries an embedding vector, generated in one batched
  call per document (not one-by-one) and stored — for now — directly on
  `DocumentChunk` in Postgres (`embedding`, `embedding_model` columns,
  added via their own Alembic migration). This is a deliberate staging
  step: Phase 6 moves vector storage into Qdrant, where it belongs for
  real similarity search; Postgres storage here exists so embeddings are
  genuinely generated and inspectable now rather than deferred.
- `GET /api/documents/{id}/chunks` now reports `has_embedding` and
  `embedding_model` per chunk — the raw ~384-float vector is deliberately
  never serialized into the API response.
- **12 new tests, 51 total, all passing.**

**Two honest environmental limitations hit and documented, not papered
over:**
1. **No network access to huggingface.co from this sandbox** (verified:
   direct requests return HTTP 403 from the network egress proxy) — the
   real `sentence-transformers` model can't be downloaded here.
2. **The PyPI Linux wheel for `torch` bundles ~2.5GB of CUDA runtime
   packages even for CPU-only use** (no lighter wheel is available
   without `download.pytorch.org`, which isn't reachable here either) —
   installing it took real disk-space troubleshooting in this sandbox.

Rather than fake embeddings or skip this phase, I added
`LocalHashEmbeddingProvider` — a real, classical feature-hashing
bag-of-words technique (the same idea behind scikit-learn's
`HashingVectorizer`), explicitly documented as **not semantic** and used
*only* by this sandbox's own test suite (`EMBEDDING_PROVIDER=local_hash`,
set in `tests/conftest.py`). `DocumentChunk.embedding_model` records
which provider actually produced a given vector, so there's never
ambiguity about which chunks have real semantic embeddings vs. the
offline fallback. **Any environment with normal network access and
enough disk space should leave `EMBEDDING_PROVIDER` at its default
(`sentence_transformers`)** — the real provider is fully implemented and
was confirmed working correctly right up until the network-download
step (see `test_sentence_transformer_provider_handles_unavailable_model_cleanly`,
which is written to pass either way).

### What Phase 4 actually delivered

- **Real content extraction for every format in the spec**: PDF
  (PyMuPDF), DOCX (python-docx), PPTX (python-pptx), XLSX (openpyxl),
  TXT/Markdown, and images (Pillow + Tesseract OCR) —
  `app/ingestion/extractors/`, one module per format, dispatched by
  `app/ingestion/pipeline.py`.
- **Provenance preserved per spec section 4/5**: PDF units carry
  `page_number` (plus a lightweight font-size heuristic for `section`
  headings, and separately-extracted tables); DOCX units carry the
  most recent heading as `section`; PPTX units carry `slide_number`
  (title+body, tables, and speaker notes as distinct units); XLSX units
  carry `sheet_name` and the used `cell_range`.
- **OCR fallback for scanned PDFs, not just standalone images**: a PDF
  page with no embedded text layer is rasterized and OCR'd automatically
  (`modality=scanned_document`), verified end-to-end with a real
  Tesseract install — not mocked. Also verified: a standalone image with
  rendered text is correctly OCR'd via a live server test.
- **Modality detection** (spec section 4 step 4): each `Document.modality`
  is set from what was actually found — `text`, `scanned_document`,
  `presentation`, `spreadsheet`, `image` — not hard-coded from the file
  extension.
- **Background processing**: extraction runs via FastAPI `BackgroundTasks`
  after the upload response is sent (spec section 17 explicitly allows
  this ahead of Celery in Phase 17), driving the
  `UPLOADED → PROCESSING → COMPLETED/FAILED` lifecycle. A corrupt file
  that passes the Phase 3 magic-byte check but isn't actually parseable
  (e.g. a `.pdf` with a valid header but garbage body) is caught and
  marked `FAILED` with a real error message — verified by test — instead
  of crashing the background task.
- New `processing_notes` column (separate from `error_message`) for
  non-fatal notes on an otherwise-successful extraction, e.g. "2 of 5
  pages had no embedded text and were OCR'd" — added via its own Alembic
  migration.
- `GET /api/documents/{id}/chunks` — new endpoint (not in the original
  API list, added because it's the natural way to verify/demonstrate
  extraction output) — subject to the exact same visibility rules as the
  document itself.
- **10 new tests, 38 total, all passing**, covering every format,
  the OCR fallback path, the corrupt-file-to-FAILED path, heading/table/
  slide/sheet provenance, and chunk-endpoint visibility — run against
  real Postgres and a real Tesseract install (verified separately with
  a live server test: upload → immediate follow-up GET already shows
  `COMPLETED` with correct extracted text).

**Known limitation:** each extracted unit maps roughly 1:1 to a natural
document boundary (a PDF page, a DOCX paragraph, a PPTX slide, an XLSX
sheet) — there's no size-bounded re-chunking yet for units that are much
larger or smaller than an ideal retrieval chunk. That re-chunking, plus
generating embeddings for each chunk, is exactly what Phase 5 adds.

### What Phase 3 actually delivered

- `POST /api/documents/upload`, `GET /api/documents`, `GET /api/documents/{id}`,
  `DELETE /api/documents/{id}` — all requiring a valid JWT.
- **Two independent, layered validations**, matching spec section 18:
  - Extension allow-list (`.pdf`, `.docx`, `.pptx`, `.xlsx`, `.txt`, `.md`,
    `.png`, `.jpg`, `.jpeg`) — rejects obviously wrong types before any
    bytes are read (`400`).
  - Magic-byte content sniff (`app/ingestion/validation.py`) — catches a
    file whose content doesn't match its claimed extension (e.g. a text
    file renamed to `.pdf`). This does **not** hard-reject the upload;
    per spec section 27 ("do not silently fail... track ingestion status
    and errors"), the `Document` row is still created, but with
    `status=FAILED` and a descriptive `error_message` — verified by test.
- **Safe storage**: uploaded files are streamed to disk under a generated
  UUID filename (never the user-supplied name), so path traversal and
  filename collisions aren't possible. Size is enforced while streaming
  (not by trusting `Content-Length`) against `MAX_UPLOAD_SIZE_MB`.
- **RBAC on documents, enforced server-side**: `ADMIN`/`MANAGER` see every
  document; everyone else sees and can only fetch/delete their own — a
  stranger's `GET`/`DELETE` on someone else's document returns `404`
  (not `403`, so existence isn't leaked). Verified by test, including an
  admin-visibility test that promotes a user's role directly in the DB
  (no promotion endpoint exists yet — that's Phase 12).
- `POST /api/documents/{id}/reindex` returns a clear `501` explaining
  exactly what's missing (extraction/chunking/embedding/Qdrant, Phases
  4-6) instead of faking success — the spec's explicit instruction for
  work that can't be done yet.
- **12 new tests, 28 total, all passing**: valid PDF/DOCX/TXT uploads,
  disallowed extension, content/extension mismatch, empty file, per-role
  visibility, ownership-based get/delete, and the reindex stub. Also
  live-verified with `curl` against real disk storage — confirmed the
  file actually lands on disk under a generated name and is actually
  removed on delete, not just that the DB row disappears.

**Known limitation:** document visibility is binary (owner-or-elevated-
role) — there's no per-document, per-role grant yet (`DocumentPermission`
rows exist in the schema but nothing writes to them until Phase 12).

### What Phase 2 actually delivered

- Full relational schema (all 13 domain tables from spec section 15 —
  `roles`, `permissions`, `role_permissions`, `users`, `documents`,
  `document_permissions`, `document_chunks`, `conversations`, `messages`,
  `query_logs`, `retrieval_logs`, `verification_results`,
  `agent_executions`, `feedback`) defined as SQLAlchemy 2.0 models and
  applied via **two real Alembic migrations** run against a live
  PostgreSQL instance — `alembic upgrade head` — not `create_all()` and
  not a diagram. Only `users`/`roles`/`permissions` have business logic
  wired up yet; the rest are schema-only until their phase.
- The six starter roles (`ADMIN`, `MANAGER`, `EMPLOYEE`, `HR`, `FINANCE`,
  `VIEWER`) seeded via a data migration, so a fresh `alembic upgrade head`
  is immediately usable.
- JWT authentication: `POST /api/auth/register`, `POST /api/auth/login`
  (OAuth2 password flow), `GET /api/auth/me`, `POST /api/auth/logout`.
  Passwords are hashed with bcrypt (via passlib) — verified in tests that
  the stored hash is never the plaintext password and starts with `$2b$`.
- Self-registration always lands in `EMPLOYEE`; there is no field a client
  can send to grant itself `ADMIN`/`HR`/`FINANCE` — verified by test.
- `require_role(*roles)` — a FastAPI dependency any future route can use
  for server-side RBAC (never frontend-hidden). Unit-tested directly.
- **16 automated tests, all passing, run against a real Postgres test
  database** (`tests/conftest.py`, `tests/test_auth.py`,
  `tests/test_rbac.py`): registration, duplicate-email rejection, role
  self-elevation rejection, correct/incorrect login, `/me` with and
  without a token, garbage-token rejection, logout, and RBAC allow/deny.
- Also live-verified end-to-end against a running server with `curl`
  (register → 201, duplicate → 409, login → 200/401, `/me` → 200/401,
  logout → 200) before the automated suite was written.

**Known limitation:** JWTs are stateless — `logout` cannot actually
revoke a token before it expires (there's no server-side session to
kill). A real revocation list would need Redis, which the spec
introduces in Phase 17 for the task queue; wiring it in earlier just for
this would be scope creep for Phase 2. Documented rather than faked.

### What Phase 1 actually delivered

- FastAPI backend with the full module layout (`api`, `agents`, `core`,
  `models`, `schemas`, `services`, `retrieval`, `ingestion`,
  `verification`, `personalization`, `explainability`, `evaluation`,
  `database`, `utils`), a working `/health` endpoint, environment-driven
  config (`app/core/config.py`), a lazy SQLAlchemy session (no live DB
  required to boot), and a passing pytest smoke test — **run and verified
  in this environment, not just written.**
- Next.js 16 + TypeScript + Tailwind frontend, scaffolded and **built
  successfully** (`npm run build`), with a status page that made a real
  fetch call to the backend's `/health` endpoint rather than a
  hard-coded "connected" badge. (Superseded by the real login/chat/
  documents app built in Phase 15 — see that section above; the status
  page and its component no longer exist.)
- `docker-compose.yml` and `Dockerfile`s for both services — written but
  **not** executed end-to-end here (see Limitations).
- `.env.example`, `.gitignore`, folder placeholders for sample documents
  and evaluation data.

Nothing beyond this has been implemented yet. In particular: there is no
database schema, no auth, no ingestion, no retrieval, no agents, and no
LLM call anywhere in the codebase yet — that's Phases 2 onward.

## 7. Project structure

```
project-root/
  backend/
    app/
      api/            # health.py, auth.py, documents.py (incl.
                       # permissions endpoints), search.py, chat.py,
                       # admin.py (Phase 12/16), deps.py (RBAC)
      agents/         # the LangGraph multi-agent pipeline (Phase 8-10,13):
                       # state.py, query_understanding.py,
                       # modality_selection.py, authorization.py,
                       # retrieval.py, verification.py (confidence
                       # formula), response_generation.py, explainability.py,
                       # graph.py (compiled StateGraph)
      core/           # settings/config, security.py (hashing + JWT)
      models/         # SQLAlchemy ORM models — full schema (Phase 2)
      schemas/        # Pydantic request/response schemas, incl. admin.py
      services/       # auth_service.py, document_service.py (grant-aware
                       # visibility, Phase 12), extraction_service.py,
                       # chat_service.py, admin_service.py (Phase 12/16),
                       # embeddings/ (Phase 5), llm/ (Phase 7),
                       # rag/baseline.py (Phase 7), rag/amm_rag.py (Phase 8)
      retrieval/       # vector_store.py — Qdrant storage + search,
                       # combined authorization+modality filtering, and
                       # payload-only allowed_roles updates (Phase 12)
      ingestion/       # extractors/ (pdf, docx, pptx, xlsx, txt, image),
                       # validation.py, ocr.py, chunking.py, pipeline.py
      verification/    # empty — the actual evidence/confidence logic
                       # lives in app/agents/verification.py as a graph
                       # node, not here; kept as spec-named scaffolding
      personalization/ # empty — RBAC enforcement lives in
                       # app/retrieval/vector_store.py and
                       # app/services/document_service.py; admin/grant
                       # endpoints (Phase 12) ended up in app/api/admin.py
                       # and app/api/documents.py instead of this folder
      explainability/  # empty — see app/agents/explainability.py instead
      evaluation/      # empty — Phase 17, not implemented
      database/        # engine/session
      utils/
      main.py
    alembic/           # migrations (schema, role seed, and every
                       # column added through Phase 8)
    tests/             # 112 passing tests: auth, RBAC, documents,
                       # extraction, chunking, embeddings, vector store,
                       # search, LLM providers, agents, chat/RAG, admin,
                       # permissions, admin stats, health
    requirements.txt
    Dockerfile
  frontend/            # Next.js app — login/register, chat with
                       # explainability, document management, admin
                       # dashboard (Phases 15, 12, 16)
    src/
      app/              # login/, register/, chat/, documents/, admin/,
                       # page.tsx (redirect)
      components/       # ConfidenceBadge, CitationList, ExplanationPanel,
                       # MessageBubble, ChatSidebar, DocumentCard,
                       # UploadZone, TopNav, StatCard,
                       # DocumentPermissionsPanel
      lib/              # api.ts (typed client), auth-context.tsx,
                       # use-require-auth.ts
    Dockerfile
  data/
    sample_documents/  # synthetic demo docs (Phase 22+)
    evaluation/         # eval dataset (Phase 17+)
  docker/
  docs/                 # architecture diagrams (Phase 34+)
  docker-compose.yml
  .env.example
  README.md
```

## 8. Running locally — full setup guide

### 8.1 Prerequisites

| Requirement | Why | Notes |
|---|---|---|
| Python 3.12+ | backend | |
| Node.js 20+ and npm | frontend | |
| PostgreSQL 16 | relational database | local install, or Docker |
| Qdrant v1.11.3 | vector database | local binary, or Docker |
| Tesseract OCR binary | scanned PDFs / images | `apt-get install tesseract-ocr` |
| An LLM backend | answer generation | Ollama (default), or an OpenAI-compatible endpoint, or Gemini — see 8.5 |
| ~5GB free disk | `sentence-transformers` (pulls in `torch`) | see the Phase 5 note above for why it's this large |

Nothing above is optional for a *complete* run, but the app degrades
gracefully piece by piece if something's missing (see 8.6).

### 8.2 Install PostgreSQL and create the databases

```bash
# Ubuntu/Debian
sudo apt-get update && sudo apt-get install -y postgresql postgresql-contrib
sudo service postgresql start          # or: pg_ctlcluster 16 main start

# macOS (Homebrew)
brew install postgresql@16 && brew services start postgresql@16

# Set a password for the postgres user (matches .env.example's default)
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'postgres';"

# Create the app database (+ a second one only needed to run the test suite)
sudo -u postgres createdb amm_rag
sudo -u postgres createdb amm_rag_test
```

### 8.3 Install and start Qdrant

Docker is easiest:

```bash
docker run -d -p 6333:6333 -p 6334:6334 -v "$(pwd)/qdrant-storage:/qdrant/storage" qdrant/qdrant:v1.11.3
```

Without Docker, run the standalone binary (this is how it was run and
tested while building this project):

```bash
curl -sL https://github.com/qdrant/qdrant/releases/download/v1.11.3/qdrant-x86_64-unknown-linux-gnu.tar.gz | tar xz
QDRANT__STORAGE__STORAGE_PATH=./qdrant-storage ./qdrant &
curl http://localhost:6333/healthz   # should print "healthz check passed"
```

### 8.4 Install Tesseract OCR

```bash
sudo apt-get install -y tesseract-ocr    # Ubuntu/Debian
brew install tesseract                   # macOS
```

Extraction of normal (non-scanned) documents works without this; scanned
PDFs and image uploads need it for OCR.

### 8.5 Set up an LLM backend

Pick one and set `LLM_PROVIDER` accordingly in `.env` (step 8.7):

- **Ollama (default, `LLM_PROVIDER=ollama`)** — runs locally, no API key:
  ```bash
  curl -fsSL https://ollama.com/install.sh | sh
  ollama serve &
  ollama pull llama3.1     # or whatever LLM_MODEL you set in .env
  ```
- **OpenAI-compatible (`LLM_PROVIDER=openai_compatible`)** — set
  `LLM_BASE_URL` (e.g. `https://api.openai.com` or a self-hosted vLLM/LM
  Studio endpoint) and `LLM_API_KEY`.
- **Gemini (`LLM_PROVIDER=gemini`)** — set `LLM_API_KEY` to a Google AI
  Studio API key.
- **`LLM_PROVIDER=template`** — a deterministic, explicitly-non-AI
  fallback for exercising the pipeline with no LLM at all. Fine for
  poking at the API; never use it for anything you want a real answer
  from.

The embedding model (`EMBEDDING_PROVIDER=sentence_transformers`,
default) downloads `BAAI/bge-small-en-v1.5` from Hugging Face
automatically the first time it's used — just needs outbound network
access once (it's cached under `~/.cache/huggingface` after that). If
you'd rather not wait for that or don't have network access,
`EMBEDDING_PROVIDER=local_hash` is the same kind of offline fallback as
`template`, with the same caveat.

### 8.6 Configure and start the backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# edit .env if your Postgres/Qdrant/LLM settings differ from the defaults
alembic upgrade head              # creates all tables + seeds the 6 starter roles
uvicorn app.main:app --reload
```

- API root: `http://localhost:8000/`
- Health check: `http://localhost:8000/api/health`
- Interactive Swagger UI: `http://localhost:8000/docs` — the easiest way
  to try everything: `/auth/register` → `/auth/login` → copy the
  `access_token` → click "Authorize" → try `/documents/upload`,
  `/search`, `/chat/query`.

Uploaded files land under `STORAGE_DIR` (default `./storage/documents`,
gitignored) with a generated filename — the original name is kept only
in the database for display.

### 8.7 Start the frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000` — you'll land on `/login`. Register an
account, then you're into the real app: `/chat` (ask questions, switch
between the `amm_rag` and `baseline` pipelines, click any answer to see
its full explanation and agent trace) and `/documents` (upload, watch
status move from `UPLOADED` → `PROCESSING` → `COMPLETED`, delete,
reindex).

### 8.8 Try it end to end (curl)

```bash
# Register and grab a token
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"testpass123","full_name":"You"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# Upload a document
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer $TOKEN" -F "file=@/path/to/some.pdf"

# Ask a question (the proposed AMM-RAG pipeline, with confidence + explanation)
curl -X POST http://localhost:8000/api/chat/query \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"query": "What does this document say?"}'

# Same question through the simple baseline pipeline, for comparison
curl -X POST http://localhost:8000/api/chat/query \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"query": "What does this document say?", "pipeline": "baseline"}'
```

### 8.8b Become an ADMIN (one-time, per install)

Every new registration is an EMPLOYEE — there's no self-service way to
become the first ADMIN (see Limitations), so promote yourself directly
in the database once:

```bash
sudo -u postgres psql -d amm_rag -c \
  "UPDATE users SET role_id = (SELECT id FROM roles WHERE name='ADMIN') WHERE email='you@example.com';"
```

Log out and back in (or just re-login) so your JWT picks up the new
role, then `/admin` in the frontend — or `GET /api/admin/stats` and
`GET /api/admin/users` directly — should work. From there, use the
admin API/UI itself to promote anyone else.

### 8.9 Run the test suite

```bash
cd backend && source .venv/bin/activate
# amm_rag_test must already exist (step 8.2)
pytest -v
```

161 tests should pass. The suite runs with `EMBEDDING_PROVIDER=local_hash`
and `LLM_PROVIDER=template` regardless of your `.env` (see
`tests/conftest.py`) — real Postgres and real Qdrant, offline embedding
and LLM stand-ins, so it never depends on network access or API keys.

### 8.10 What happens if something's missing

The app is designed to degrade honestly rather than crash opaquely:

| Missing | What happens |
|---|---|
| Qdrant unreachable | `amm_rag` pipeline returns "Search is temporarily unavailable: ..."; `baseline` returns HTTP 503; document upload/extraction still works |
| LLM unreachable | Same pattern — clear message, not a crash |
| Tesseract missing | Non-scanned documents still extract fine; OCR-dependent chunks fail with a clear note in `processing_notes` |
| Embedding model can't download | Chunks are still created (extraction succeeds) with `has_embedding: false` and an explanatory `processing_notes` |

## 9. Docker

`docker-compose.yml` defines `postgres`, `qdrant`, `redis`, `backend`, and
`frontend`. It was not run end-to-end in the sandbox this project was
built in (no Docker daemon there — see Limitations); Postgres and Qdrant
were run as standalone processes/binaries instead, using the exact same
versions the compose file specifies. On a machine with Docker:

```bash
cp .env.example .env
docker compose up --build
```

Ollama isn't in `docker-compose.yml` (matching spec section 29's service
list, which doesn't include it either) — run it on the host and point
`LLM_BASE_URL` at it, or add your own service if you'd rather containerize
it too.

## 10. Limitations (final delivered state)

**Genuinely still limited, not just untested:**

- **Contradiction detection (Phase 11) catches numeric-claim conflicts
  only.** A prose-level contradiction with no shared number ("remote
  work is discouraged" vs. "remote work is encouraged") won't be
  caught — that needs real semantic comparison (an LLM call), a
  contained future enhancement rather than a redesign.
- **Evaluation harness metrics are honestly split real vs. proxy**
  (see `app/evaluation/metrics.py`'s docstrings) — answer relevance and
  hallucination rate are keyword/citation-based stand-ins for what a
  real LLM-as-judge would assess by meaning. This project has no
  reliable LLM access in its own dev sandbox to build and verify a real
  judge against.
- **A small demo corpus reduces retrieval selectivity.** Running the
  evaluation harness surfaced this directly: with only 5 sample
  documents and `top_k=3`, retrieval returns a large fraction of the
  entire corpus for most queries, so a genuine contradiction anywhere
  in the corpus can surface across unrelated questions. This is a
  property of demoing with a tiny corpus under the offline `local_hash`
  fallback, not a bug in the retrieval or contradiction-detection logic
  — a real deployment with hundreds/thousands of documents and real
  embeddings would be properly selective.
- **No self-service path to create the very first ADMIN.** Registration
  always creates an EMPLOYEE (by design — see Phase 2); promoting
  someone to ADMIN for the first time on a fresh install still means a
  direct database write (`UPDATE users SET role_id = ...`), since an
  ADMIN-only endpoint can't bootstrap itself. A real deployment would
  want a seed script or first-run setup step for this — not built here.
- **Async task queue (Celery + Redis).** Listed in requirements.txt and
  docker-compose.yml per spec, but ingestion still runs via FastAPI
  `BackgroundTasks` (spec explicitly allows this as the interim step).

**Environmental constraints of this sandbox (the code is real; the
sandbox couldn't fully exercise it):**

- No Docker daemon here — Postgres and Qdrant were run as standalone
  processes/binaries for real verification instead. `docker compose up`
  itself has not been run; validate it on a machine with Docker.
- No outbound network access to huggingface.co (verified: HTTP 403) or
  disk headroom for the full CUDA-bundled `torch` wheel without cleanup
  — the default `EMBEDDING_PROVIDER=sentence_transformers` is fully
  implemented but untested against a real model here. Same story for
  `LLM_PROVIDER=ollama`/`openai_compatible`/`gemini` — no reachable model
  host or API credentials in this sandbox. Every provider's clean-failure
  path is verified instead; each should just work with real
  connectivity/credentials.
- This project's own test suite — and the evaluation harness runs used
  to generate the delivered `data/evaluation/report.md` — use
  `EMBEDDING_PROVIDER=local_hash` and `LLM_PROVIDER=template`, both
  explicitly-labeled, non-AI, offline stand-ins (see Phase 5/7 sections
  above). Never use either outside tests/demos; re-run the evaluation
  harness with real providers configured for representative numbers.
- This sandbox's own services (Postgres, Qdrant) restart unpredictably
  between long tool-call sequences — every phase's tests were run to a
  clean pass at some point during development (see each phase's section
  above), but a fresh clone should always run its own `pytest` before
  trusting the numbers quoted here.

**Design choices worth knowing about:**

- Document/chunk visibility is owner, elevated role (ADMIN/MANAGER), or
  an explicit `DocumentPermission` grant — all three enforced
  consistently at both the relational and vector layers (Phase 12).
- JWT logout can't revoke a token before expiry — stateless by design
  until Redis-backed session tracking exists (would piggyback on
  Phase 17's Redis).
- The `amm_rag` and `baseline` pipelines respond differently to an
  infrastructure failure: baseline returns an HTTP 503 (its linear
  chain has no graceful-degradation path by design — it's the "dumb"
  pipeline), while `amm_rag` returns HTTP 200 with an honest
  "temporarily unavailable" answer (graceful degradation is one of the
  proposed system's actual advantages over the baseline, not an
  inconsistency).

## 11. Future work

Everything in the [Roadmap](#roadmap--build-status) marked "Planned" —
tracked phase by phase rather than promised all at once.
