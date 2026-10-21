# PROJECT DOCUMENTATION

## Adaptive Multi-Agent Multimodal RAG (AMM-RAG) for Enterprise Knowledge Management

| | |
|---|---|
| **Document scope** | Complete documentation of the codebase as it exists in this repository |
| **Based on** | Direct inspection of source code, configuration files, dependencies, tests, and the project README |
| **Project root** | `amm-rag-final-v4/` |
| **Status** | Functional full-stack application — see [§13 Limitations](#13-limitations-and-future-enhancements) for what is implemented vs. planned |
| **Validation** | 161-test suite passes against real PostgreSQL + Qdrant; live evidence recorded in `evidence/` (`evidence/MANIFEST.md` lists every artifact with its producing command, timestamp and SHA-256) — see [§12.6](#126-recorded-evidence-evidence) |

### Contents

1. [Project Overview](#1-project-overview)
2. [Project Requirements](#2-project-requirements)
3. [Technology Stack](#3-technology-stack)
4. [System Architecture](#4-system-architecture)
5. [Project Structure](#5-project-structure)
6. [Working Methodology](#6-working-methodology)
7. [Module Description](#7-module-description)
8. [Installation and Setup](#8-installation-and-setup)
9. [Configuration](#9-configuration)
10. [Features and Functionality](#10-features-and-functionality)
11. [Data Flow](#11-data-flow)
12. [Testing and Validation](#12-testing-and-validation)
13. [Limitations and Future Enhancements](#13-limitations-and-future-enhancements)
14. [Conclusion](#14-conclusion)

---

## 1. Project Overview

### 1.1 Introduction

**AMM-RAG** is a full-stack enterprise knowledge platform. A user uploads the
documents their organization works with (PDFs, Word files, spreadsheets, slide
decks, images, scanned pages) and then asks natural-language questions in a chat
interface. The system retrieves only evidence that user is *allowed* to see,
verifies the quality of that evidence, generates an answer **grounded in it with
page-level citations**, and shows a **confidence score** plus a transparent
per-agent execution trace explaining how the answer was produced.

It is a two-component application:

- **Backend** — Python / FastAPI REST API (`backend/`) with a LangGraph
  multi-agent retrieval pipeline, PostgreSQL for structured data, and Qdrant
  for vector search.
- **Frontend** — Next.js / React single-page application (`frontend/`) with
  login/register, chat with an explainability panel, document management, and
  an admin dashboard.

### 1.2 Problem statement

Traditional enterprise search is keyword-based and cannot answer natural-language
questions across heterogeneous formats. Plain LLM chatbots, in turn:

- **Hallucinate** when they lack grounded evidence,
- **Ignore access control** (retrieving data the asker should not see),
- **Cannot justify** why an answer should be trusted.

Enterprises need answers that are *verifiable*: sourced, access-scoped, and
accompanied by a measurable confidence signal.

### 1.3 Objective

Build a real, working platform where a question results in:

1. Intent and required-modality understanding,
2. Selection of a retrieval strategy and the specialized agents to run,
3. Retrieval of **only** evidence the user is authorized to see,
4. Verification of that evidence for relevance, consistency and coverage,
5. An interpretable confidence score computed from measurable signals,
6. An answer grounded in the retrieved evidence, with citations,
7. A high-level explanation of how the answer was produced.

### 1.4 Purpose

To deliver an enterprise knowledge system in which every answer is traceable —
confidence-aware, access-scoped, and explainable — rather than a chatbot that
merely sounds plausible. The design decisions behind this (why RAG, why
multi-agent, why a computed confidence score instead of LLM self-rating, why
query-time authorization) are argued in detail in `README.md` §5.

---

## 2. Project Requirements

> **Source note:** Functional/non-functional requirements below are derived
> from what the code *actually implements* (plus the README roadmap for
> explicitly planned items, marked as such). Hardware figures marked
> *recommended* are not stated in the repository — the only hardware figure the
> repo states explicitly is the ~5 GB free-disk requirement for
> `sentence-transformers` (see `backend/requirements.txt`).

### 2.1 Functional requirements (implemented)

| # | Requirement | Where implemented |
|---|---|---|
| F1 | User registration, login (JWT), session lookup, logout | `app/api/auth.py`, `app/services/auth_service.py`, `app/core/security.py` |
| F2 | Role-based access control with 6 seeded roles (ADMIN, MANAGER, EMPLOYEE, HR, FINANCE, VIEWER) | `app/api/deps.py`, migration `68cfbf2b06ef_seed_default_roles.py` |
| F3 | Document upload with extension allow-list + magic-byte content sniffing, size limit (50 MB) | `app/api/documents.py`, `app/ingestion/validation.py`, `app/services/storage.py` |
| F4 | Content extraction for PDF, DOCX, PPTX, XLSX, TXT/MD, images (+ OCR fallback for scanned PDFs) | `app/ingestion/extractors/`, `app/ingestion/ocr.py` |
| F5 | Size-bounded chunking with overlap, preserving provenance (page/slide/sheet/section) | `app/ingestion/chunking.py` |
| F6 | Embeddings per chunk (sentence-transformers default, offline hash fallback) | `app/services/embeddings/` |
| F7 | Vector storage and query-time authorization filtering in Qdrant | `app/retrieval/vector_store.py` |
| F8 | Adaptive multi-agent RAG pipeline (LangGraph) with conditional confidence routing | `app/agents/graph.py` |
| F9 | Simple baseline pipeline for comparison | `app/services/rag/baseline.py` |
| F10 | Chat with persistent conversations, citations, pipeline tag, confidence score | `app/api/chat.py`, `app/services/chat_service.py` |
| F11 | Explainability payload: confidence, evidence quality, strategy, modalities, per-agent trace | `app/agents/explainability.py` |
| F12 | Per-document permission grants to roles (ADMIN-only), synced to Qdrant payload | `app/api/documents.py`, `app/services/document_service.py` |
| F13 | Numeric contradiction detection between sources, wired into confidence and answers | `app/agents/contradiction_detection.py` |
| F14 | Admin analytics: stats, user listing, role changes | `app/api/admin.py`, `app/services/admin_service.py` |
| F15 | Query/agent audit logging (`query_logs`, `retrieval_logs`, `verification_results`, `agent_executions`) | `app/models/logs.py` |
| F16 | Evaluation harness (8-case dataset, baseline vs. amm_rag, JSON+MD reports) | `app/evaluation/`, `data/evaluation/` |
| F17 | Frontend: login/register, chat with explainability panel + pipeline selector, document management, admin dashboard | `frontend/src/` |
| F18 | Conversation deletion (owner-scoped, 404-hiding) | `DELETE /api/chat/conversations/{id}` |
| F19 | LLM-written explanation of any answer on demand (llama via Ollama by default), with an honest labelled fallback when no model is reachable | `POST /api/chat/messages/{id}/explain` (`app/api/chat.py`) |
| F20 | Live ingestion progress: 0–100% + stage label per document, polled by the documents UI alongside byte-level upload % | `documents.processing_progress` / `processing_stage`, `app/services/extraction_service.py`, `frontend/src/components/DocumentCard.tsx` |

### 2.2 Non-functional requirements (implemented)

| # | Requirement | How it is met |
|---|---|---|
| N1 | **Security** — never leak existence of others' resources | Ownership checks return `404` (not `403`) for documents and conversations |
| N2 | **Authorization at retrieval time** | Qdrant query-time filter (`allowed_roles`, `owner_id`) — unauthorized chunks are never sent to the LLM |
| N3 | **Honest degradation** | Unreachable Qdrant/LLM/model → clear message, never a crash or fake answer (README §8.10 table) |
| N4 | **Auditability** | Confidence formula uses fixed, configurable weights; every query writes log rows; agent trace is exposed |
| N5 | **Portability** | All external dependencies (DB, vector store, cache, LLM, embeddings) selected via environment variables |
| N6 | **File-safety** | Uploaded files stored under generated UUID names (no path traversal / filename collisions); size enforced while streaming |
| N7 | **Responsive UI** | Verified at 390 / 768 / 1024 / 1440 px breakpoints (mobile drawer, icon-only nav, wrapping card actions) |
| N8 | **API discoverability** | Auto-generated OpenAPI docs at `/docs` |

### 2.3 Software requirements

| Software | Version / note | Verified on this machine |
|---|---|---|
| Python | 3.12+ (README); code targets 3.12 | Python 3.12.1 ✅ |
| Node.js | 20+ (README); Next.js 16 requires modern Node | Node v24.18.1 ✅ |
| PostgreSQL | 16 | `postgres:16-alpine` container running ✅ |
| Qdrant | v1.11.3 (version pinned in compose) | `qdrant/qdrant:v1.11.3` running ✅ |
| Redis | 7 (compose) | `redis:7-alpine` running ✅ |
| Tesseract OCR | Required for scanned PDFs / images | v5.4.0 on PATH ✅ |
| Ollama (or other LLM backend) | Default provider `ollama`, model `llama3.1` | running with `llama3.1` pulled ✅ |
| Docker Desktop | Optional — infra containers | running ✅ |
| Git, VS Code (or any editor/terminal) | — | — |

### 2.4 Hardware requirements

| Resource | Requirement | Source |
|---|---|---|
| Free disk | **~5 GB** (sentence-transformers pulls in `torch`, whose PyPI wheel bundles CUDA runtime packages even for CPU-only use) | Stated in `backend/requirements.txt` |
| RAM | *Recommended* ≥ 8 GB total (Python backend + embedding model + Postgres/Qdrant/Redis + Node dev server) | *Recommendation — not stated in repo* |
| CPU | *Recommended* any modern multi-core x64/ARM | *Recommendation — not stated in repo* |
| GPU | Not required — embeddings and `llama3.1` run on CPU (slower) | Inference paths are HTTP/CPU by default |

---

## 3. Technology Stack

### 3.1 Overview table

| Layer | Technology | Version (pinned) | Purpose |
|---|---|---|---|
| **Languages** | Python | 3.12 | Backend, agents, tests |
| | TypeScript | (Next.js 16 toolchain) | Frontend |
| **Web framework** | FastAPI | 0.115.0 | REST API, DI, OpenAPI docs |
| | Uvicorn | 0.30.6 | ASGI server |
| **Frontend** | Next.js | 16.3.4 | React app router, dev server, build |
| | React | 19.2.8 | UI library |
| | Tailwind CSS | v4 (`@tailwindcss/postcss` ^4) | Utility styling + design tokens in `globals.css` |
| **Validation / config** | Pydantic / pydantic-settings | 2.9.2 / 2.5.2 | Schemas, typed `.env` settings |
| **ORM / DB** | SQLAlchemy | 2.0.35 | ORM models, sessions |
| | psycopg2-binary | 2.9.9 | PostgreSQL driver |
| | Alembic | 1.13.2 | Schema migrations (7 migrations) |
| **Vector DB client** | qdrant-client | 1.11.2 | Vector upsert/search against Qdrant server |
| **Orchestration** | LangGraph | 0.2.28 | Explicit multi-agent state graph |
| | langchain-core | 0.3.6 | Graph/state primitives |
| **Embeddings** | sentence-transformers | 3.1.1 | `BAAI/bge-small-en-v1.5` (384-dim) |
| **LLM access** | httpx (via providers) | 0.27.2 | Raw REST calls — no vendor SDKs |
| **Auth** | passlib + bcrypt, python-jose | 1.7.4 / 4.0.1 / 3.3.0 | Password hashing, JWT (HS256) |
| **Document parsing** | PyMuPDF, python-docx, python-pptx, openpyxl, Pillow, pytesseract | 1.24.10 / 1.1.2 / 0.6.23 / 3.1.5 / 10.4.0 / 0.3.13 | PDF, DOCX, PPTX, XLSX, images + OCR |
| **Async queue (planned)** | Celery 5.4.0, Redis 5.0.8 | installed | **Not yet wired** — ingestion uses FastAPI `BackgroundTasks` today |
| **Testing** | pytest, httpx | 8.3.3 / 0.27.2 | 161-test backend suite |
| **Lint / build** | ESLint (`eslint` script), `tsc`, `next build` | — | Frontend gates |
| **Containers** | Docker Compose | compose file v3-style | postgres / qdrant / redis / backend / frontend |

### 3.2 Databases and external services

| Service | Role | Default endpoint |
|---|---|---|
| PostgreSQL 16 | Relational store: users, roles, documents, chunks, conversations, logs | `localhost:5433` (Docker host mapping; in-container `5432`) |
| Qdrant v1.11.3 | Vector store: embeddings + access-control payload, collection `enterprise_knowledge` | `http://localhost:6333` |
| Redis 7 | Cache / (future) task broker | `redis://localhost:6379/0` |
| Ollama | Local LLM (`llama3.1`) via `/api/generate` | `http://localhost:11434` |
| Hugging Face | One-time download of `BAAI/bge-small-en-v1.5` (cached in `~/.cache/huggingface`) | network, first run only |

### 3.3 Pluggable provider APIs

The backend talks to LLMs through a common `LLMProvider` interface
(`app/services/llm/base.py`) with four implementations selected by
`LLM_PROVIDER`:

| Provider | Protocol | Status |
|---|---|---|
| `ollama` | REST `/api/generate` + `/api/embeddings` | **Default, implemented** |
| `openai_compatible` | REST `/v1/chat/completions` + `/v1/embeddings` (works with OpenAI, vLLM, LM Studio…) | Implemented |
| `gemini` | Google `generateContent` REST API | Implemented |
| `template` | Deterministic echo of retrieved context — **explicitly not AI**, used only by the test suite | Implemented (tests only) |

Embeddings mirror the same pattern
(`app/services/embeddings/`): `sentence_transformers` (default) and
`local_hash` (offline, non-semantic — tests/demos only).

---

## 4. System Architecture

### 4.1 Architectural style

A **layered client–server architecture** with an internal **orchestrated
multi-agent pipeline**:

```
┌─────────────────────────────────────────────────────────────────────────┐
│  FRONTEND  —  Next.js 16 (React 19, Tailwind 4)   http://localhost:3000 │
│  pages: /login /register /chat /documents /admin                        │
│  lib/api.ts (typed fetch client, JWT in localStorage)                   │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTP/JSON  (Bearer JWT, CORS: :3000)
┌───────────────────────────────▼─────────────────────────────────────────┐
│  API LAYER  —  FastAPI (prefix /api)                    :8000           │
│  routers: health · auth · documents · search · chat · admin             │
│  deps: current_user (JWT), require_role(...)                            │
├─────────────────────────────────────────────────────────────────────────┤
│  SERVICE LAYER                                                          │
│   auth_service   document_service   extraction_service   chat_service   │
│   admin_service  storage                                                 │
│        │                                                                │
│   ┌────┴──────────────┐        ┌───────────────────────────────┐        │
│   │ RAG pipelines     │        │ INGESTION (BackgroundTasks)   │        │
│   │  · amm_rag (graph)│        │ validate → extract → chunk →  │        │
│   │  · baseline       │        │ embed → upsert Qdrant         │        │
│   └────┬──────────────┘        └───────┬───────────────┬───────┘        │
│        │ LangGraph                    │               │                │
│   ┌────▼────────────────────┐         │               │                │
│   │ AGENTS (StateGraph)     │         ▼               ▼                │
│   │ query_understanding →   │      PostgreSQL      Qdrant              │
│   │ modality_selection →    │      (14 tables)     (vectors +          │
│   │ authorization_context → │      :5433           allowed_roles)      │
│   │ adaptive_retrieval →    │                       :6333              │
│   │ evidence_verification ──┼── high/medium ─► response_generation      │
│   │        │                │── low ─────────► safe_fallback (no LLM)  │
│   │        └── infra error ─┼───────────────► safe_fallback             │
│   │ explainability ─► END   │                                           │
│   └─────────────────────────┘                                           │
├─────────────────────────────────────────────────────────────────────────┤
│  EXTERNAL:  Ollama (:11434, llama3.1)   sentence-transformers (local)  │
│             Redis (:6379, reserved for future Celery)                  │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Component interaction rules

- **Thin entrypoint** — `app/main.py` only assembles the app (middleware,
  routers, lifespan); business logic lives in `services/`, `agents/`,
  `retrieval/`, `ingestion/`.
- **Routers → services → models.** Route handlers (`app/api/*.py`) do auth
  and HTTP concerns; services own transactions and policy.
- **One authorization policy** — the same visibility rule (owner **or**
  elevated role ADMIN/MANAGER **or** a `DocumentPermission` grant for the
  user's role) is enforced in the relational layer
  (`document_service.py`) *and* the vector layer (`vector_store.py`).
- **Configuration singleton** — `get_settings()` (`lru_cache`) reads `.env`
  once via pydantic-settings; every external dependency is injectable.
- **Compiled graph** — the LangGraph graph is compiled once at import
  (`get_compiled_graph()`, `lru_cache`); per-request data lives in the
  `RAGState` dict passed to `graph.invoke()`.

### 4.3 The multi-agent graph (conditional routing)

```
START
  │
Query Understanding        (rule-based classifier — deliberately not an LLM call)
  │
Modality Selection         (maps detected modalities → Qdrant filter)
  │
Authorization Context      (explicit RBAC context node)
  │
Adaptive Retrieval         (Qdrant search with combined auth+modality filter)
  │
Evidence Verification      (confidence formula over 4 weighted signals)
  │
  ├─ quality=high ─────────────────► Response Generation (LLM called)
  ├─ quality=medium, attempt < 2 ──► Additional Retrieval ─► (back to) Retrieval
  ├─ quality=medium, already retried ► Response Generation
  ├─ quality=low ──────────────────► Safe Fallback (LLM NEVER called)
  └─ retrieval_error (infra) ──────► Safe Fallback (honest failure message)
  │
Explainability             (compiles explanation + agent_trace)
  │
END
```

Implemented in `app/agents/graph.py`; both terminal paths converge on
`explainability`, so every answer (including refusals) carries its trace.

---

## 5. Project Structure

```
amm-rag-final-v4/
├── README.md                    # Project README: phases, design rationale, setup (§8), limitations
├── PROJECT_DOCUMENTATION.md     # This document
├── docker-compose.yml           # 5 services: postgres, qdrant, redis, backend, frontend
├── .env.example                 # Template for backend env vars (no real secrets)
├── .gitignore                   # Ignores .env, venvs, node_modules, storage/, caches
│
├── backend/
│   ├── main.py → app/main.py    # (see below) FastAPI entrypoint
│   ├── alembic.ini              # Alembic config
│   ├── alembic/versions/        # 7 migrations: initial schema, role seed,
│   │                            #   embedding columns, sequence_index,
│   │                            #   processing_notes, chat pipeline+citations,
│   │                            #   processing progress+stage
│   ├── requirements.txt         # Pinned deps with per-phase commentary
│   ├── Dockerfile               # python:3.12-slim + tesseract-ocr
│   ├── .dockerignore
│   ├── pytest.ini               # Warning filters for jose/passlib deprecations
│   ├── storage/documents/       # Runtime upload dir (generated UUID filenames, gitignored)
│   ├── tests/                   # 161 tests (see §12)
│   │   ├── conftest.py          # Test DB (amm_rag_test), temp storage, provider overrides
│   │   ├── fixtures.py          # Sample documents / helper fixtures
│   │   └── test_*.py            # 18 test modules
│   └── app/
│       ├── main.py              # FastAPI app: CORS, /api router, lifespan, "/" root
│       ├── api/                 # HTTP layer
│       │   ├── routes.py        # Aggregates all routers under prefix /api
│       │   ├── health.py        # GET /api/health
│       │   ├── auth.py          # register / login / me / logout│   │   ├── documents.py     # upload, list, get, chunks, delete, reindex, permissions
│   │   ├── search.py        # POST /api/search (raw retrieval)
│   │   ├── chat.py          # query, explain (LLM), conversations list/get/delete
│       │   ├── admin.py         # users, role patch, roles, stats
│       │   └── deps.py          # current_user (JWT), require_role()
│       ├── agents/              # LangGraph multi-agent pipeline
│       │   ├── graph.py         # StateGraph build + compiled cache + routing fn
│       │   ├── state.py         # RAGState TypedDict (per-invocation state)
│       │   ├── query_understanding.py   # Rule-based intent/modality classifier
│       │   ├── modality_selection.py    # Modalities → Qdrant filter
│       │   ├── authorization.py         # RBAC context node
│       │   ├── retrieval.py              # Adaptive retrieval (+ widened retry)
│       │   ├── verification.py           # Confidence formula + evidence quality
│       │   ├── contradiction_detection.py# Deterministic numeric-claim comparison
│       │   ├── response_generation.py    # LLM answer + safe_fallback node
│       │   └── explainability.py         # explanation + agent_trace compilation
│       ├── core/
│       │   ├── config.py        # pydantic Settings (all env-driven config)
│       │   └── security.py      # bcrypt hashing, JWT create/decode
│       ├── database/            # Engine/session factory (lazy — no live DB needed to boot)
│       ├── models/              # SQLAlchemy 2.0 models — 14 tables:
│       │   │                    #   roles, permissions, role_permissions (assoc),
│       │   │                    #   users, documents, document_permissions,
│       │   │                    #   document_chunks, conversations, messages,
│       │   │                    #   feedback, query_logs, retrieval_logs,
│       │   │                    #   verification_results, agent_executions
│       │   ├── user.py  document.py  chat.py  logs.py  feedback.py  enums.py
│       ├── schemas/             # Pydantic request/response models: auth, document,
│       │                        #   search, chat, admin
│       ├── services/
│       │   ├── auth_service.py      # Register/login/role logic│   │   ├── document_service.py  # Visibility policy, grants, listing
│   │   ├── extraction_service.py # Background task: UPLOADED→PROCESSING→COMPLETED/FAILED,
│   │   │                        #   publishing progress % + stage at each phase
│       │   ├── chat_service.py      # Conversation/message persistence, ownership 404s
│       │   ├── admin_service.py     # Stats aggregation, user/role admin
│       │   ├── storage.py           # Safe file persistence under UUID names
│       │   ├── llm/                 # base, factory, ollama, openai_compatible,
│       │   │                        #   gemini, template providers
│       │   ├── embeddings/          # base, factory, sentence_transformer_provider,
│       │   │                        #   local_hash_provider
│       │   └── rag/
│       │       ├── amm_rag.py       # Proposed pipeline (runs the graph)
│       │       └── baseline.py      # Spec §21 baseline (Query → Vector → LLM)
│       ├── retrieval/
│       │   └── vector_store.py      # Qdrant collection mgmt, filtered search,
│       │                            #   set_payload role-sync, delete-by-document
│       ├── ingestion/
│       │   ├── validation.py        # Extension allow-list + magic-byte sniff
│       │   ├── pipeline.py          # file_type → extractor dispatch table
│       │   ├── chunking.py          # Size-bounded re-chunking with overlap
│       │   ├── ocr.py               # Tesseract wrapper (incl. scanned-PDF rasterize)
│       │   └── extractors/          # pdf, docx, pptx, xlsx, txt, image (+ base)
│       ├── evaluation/
│       │   ├── run_evaluation.py    # End-to-end harness (writes report.json/md)
│       │   └── metrics.py           # REAL vs PROXY-labelled metrics
│       ├── explainability/          # ⚠ Empty placeholder — real logic in app/agents/explainability.py
│       ├── personalization/         # ⚠ Empty placeholder — RBAC lives in retrieval/ + services/
│       ├── verification/            # ⚠ Empty placeholder — logic in app/agents/verification.py
│       └── utils/                   # Shared helpers
│
├── frontend/
│   ├── package.json             # scripts: dev / build / start / lint (eslint)
│   ├── next.config.ts           # devIndicators: false
│   ├── tsconfig.json, postcss config, eslint config
│   ├── Dockerfile               # node:20-alpine multi-stage (deps → builder → run)
│   ├── .env.local.example       # NEXT_PUBLIC_API_BASE_URL template
│   ├── .env.local               # (local, gitignored) points at http://localhost:8000
│   └── src/
│       ├── app/
│       │   ├── layout.tsx       # Root layout, metadata description
│       │   ├── page.tsx         # "/" → redirects to /chat or /login
│       │   ├── globals.css      # Design tokens (palette, shadows, serif/sans),
│       │   │                    #   @layer components: .card/.input/.select/.pill…
│       │   ├── login/page.tsx   # Sign-in form (AuthShell split layout)
│       │   ├── register/page.tsx# Registration form (starts as EMPLOYEE)
│       │   ├── chat/page.tsx    # Chat: sidebar + thread + composer (pipeline
│       │   │                    #   selector Adaptive/Baseline) + explanation aside
│       │   ├── documents/page.tsx # Upload zone, polling list, delete/reindex,
│       │   │                    #   Manage access (ADMIN)
│       │   └── admin/page.tsx   # Stat cards, ingestion breakdown, agent table,
│       │                        #   user table with role dropdown (ADMIN-only)
│       ├── components/
│       │   ├── TopNav.tsx               # Responsive top navigation (icon-only <520px)
│       │   ├── ChatSidebar.tsx          # Conversation list + hover delete + mobile drawer
│       │   ├── MessageBubble.tsx        # Messages + citations + pipeline badge +
│       │   │                            #   Explain button (inline LLM explanation)
│       │   ├── ExplanationPanel.tsx     # "Why this answer?" — confidence + agent trace
│       │   ├── CitationList.tsx         # Source chips with page/score
│       │   ├── ConfidenceBadge.tsx      # Semantic confidence colors
│       │   ├── DocumentCard.tsx         # Status, % progress bar + stage label,
│       │   │                            #   actions (wraps on phones)
│       │   ├── DocumentPermissionsPanel.tsx # Grant/revoke role access (ADMIN)
│       │   ├── UploadZone.tsx           # Drag-and-drop upload with byte-level %
│       │   ├── StatCard.tsx, CountUp.tsx, Toast.tsx
│       │   ├── AuthShell.tsx            # Shared login/register layout
│       │   └── icons.tsx                # Hand-rolled SVG icon set (incl. LogoMark)
│       └── lib/
│           ├── api.ts            # Typed fetch client for every endpoint
│           ├── auth-context.tsx  # JWT + user in localStorage-backed context
│           ├── use-require-auth.ts # Guard hook → redirects to /login
│           └── spotlight.ts      # Pointer-following glow helper (zero-dep)
│
├── data/
│   ├── sample_documents/         # 5 synthetic demo TXT docs (incl. a deliberately
│   │                             #   conflicting pair for contradiction demos)
│   └── evaluation/               # dataset.json (8 cases), report.json, report.md
│
├── docker/                       # ⚠ Placeholder only (.gitkeep)
└── docs/                         # ⚠ Placeholder only (.gitkeep) — no diagrams yet
```

**Unclear/missing items (stated, not assumed):** the repository contains no
`LICENSE`, no CI configuration (no `.github/workflows`), and `docker/` and
`docs/` are empty placeholders. The README references "architecture diagrams
(Phase 34+)" that do not exist yet.

---

## 6. Working Methodology

End-to-end workflows exactly as the code implements them.

### 6.1 User onboarding

1. **Register** — `POST /api/auth/register` with email/password/full name.
   `auth_service` hashes the password with bcrypt and inserts a user whose
   `role_id` is always **EMPLOYEE** (no client field can self-elevate).
   Returns a JWT (HS256, 24 h expiry).
2. **Frontend** stores the token + user profile in `localStorage`
   (`auth-context.tsx`); every subsequent request sends
   `Authorization: Bearer <token>`; `use-require-auth.ts` redirects
   unauthenticated visitors to `/login`.
3. **First ADMIN (one-time, by direct DB write)** — there is deliberately no
   self-service path to create the first admin (see §13). Promote once via SQL
   (§8.8), re-login, then `/admin` unlocks.

### 6.2 Document ingestion (upload → searchable)

```
Browser (UploadZone)
   │  POST /api/documents/upload   (multipart, ≤ 50 MB)
   ▼
validation.py ── extension allow-list (9 extensions)
   │              magic-byte sniff → mismatch ⇒ Document.status=FAILED (row still created)
   ▼
storage.py ── streams bytes to ./storage/documents/<generated-uuid>.<ext>
   ▼
Document row created: status=UPLOADED, stage="Queued for processing",
   │  original name kept only in DB (response returned immediately)
   │  (the frontend's upload-% bar meanwhile tracks the multipart bytes
   │  via XHR progress events)
   ▼  FastAPI BackgroundTask (async, non-blocking)
extraction_service.py
   │  status → PROCESSING; progress + stage committed at every phase
   │  (Preparing 5% → Extracting 20% → Chunking 45% → Embedding 60%
   │   → Indexing 85% → Finalizing 95%)
   │  pipeline.py dispatches by extension → extractor (pdf/docx/pptx/xlsx/txt/image)
   │    · PDF pages with no text layer → rasterize + Tesseract OCR (modality=scanned_document)
   │    · provenance kept: page_number / slide_number / sheet_name+cell_range / section
   │  failure anywhere → status=FAILED + error_message (task never crashes silently)
   ▼
chunking.py ── structural units split at word/line boundaries if >1000 chars,
   │           150-char overlap; consecutive chunks share overlap words
   ▼
embeddings factory ── sentence_transformers (default) batches all chunk vectors
   │                  model unavailable ⇒ chunks still stored with has_embedding=false
   │                  and explanatory processing_notes (graceful degradation)
   ▼
vector_store.upsert ── Qdrant points with payload:
   document_id, chunk_id, file_name, page/slide/sheet, modality,
   owner_id, allowed_roles
   ▼
status → COMPLETED, progress → 100%
   (frontend polls every 1.5 s while UPLOADED/PROCESSING, showing the
    stage label + a bar that creeps forward between polls)
```

### 6.3 Asking a question (chat → answer)

1. **Composer submit** — `POST /api/chat/query` with
   `{query, pipeline: "amm_rag"|"baseline", conversation_id?}`.
2. **Route handler** (`chat.py`) authenticates, resolves/creates the
   conversation (404 if not yours), then invokes the chosen pipeline.
3. **amm_rag pipeline** (`app/services/rag/amm_rag.py`) compiles nothing per
   request — it calls `graph.invoke({query, user, top_k: 5, ...})`:
   - *Query Understanding* classifies intent/modalities (rules, no LLM).
   - *Modality Selection* turns modalities into a Qdrant filter.
   - *Authorization Context* records the RBAC context.
   - *Adaptive Retrieval* searches Qdrant with **auth + modality filters
     combined** (authorization is a query-time filter, never a post-filter).
   - *Evidence Verification* computes
     `confidence = 0.35·retrieval + 0.25·agreement + 0.20·source_quality + 0.20·coverage`,
     applies the contradiction penalty (0.15 × count, capped 0.5), and labels
     quality **high ≥ 0.85 / medium ≥ 0.65 / low**.
   - *Routing* per §4.3: medium triggers **one** widened retry
     (`top_k` doubled, max 2 attempts); low confidence → **Safe Fallback that
     never calls the LLM**; an infrastructure error → honest
     "Search is temporarily unavailable…" message.
   - *Response Generation* prompts the LLM (Ollama `llama3.1` by default)
     with retrieved chunks and demands citations; contradictions must be
     disclosed to the LLM.
   - *Explainability* compiles `explanation` + `agent_trace`.
4. **Persistence** — user message + assistant message (content, citations
   JSON, pipeline tag, confidence) are written with increasing
   `sequence_index`; a `QueryLog`, `VerificationResult`, and per-agent
   `AgentExecution` rows are written for analytics.
5. **Response** returns `answer`, `citations[]` (file, page, score),
   `confidence_score`, `evidence_quality`, `explanation`, `agent_trace`.
6. **Frontend** renders the message (`MessageBubble` + `CitationList` +
   `ConfidenceBadge`); clicking it loads the explanation into the right-hand
   panel (`ExplanationPanel` — confidence, evidence quality, strategy,
   modalities, full per-agent trace).
7. **Explain (on demand)** — pressing a message's **Explain** button calls
   `POST /api/chat/messages/{id}/explain`; the route recovers the question
   from the conversation thread, prompts the configured LLM (llama via
   Ollama by default) with question + answer + citations + confidence, and
   returns a plain-language explanation the bubble expands inline with a
   model chip. No model reachable ⇒ still HTTP 200, with a deterministic
   structural explanation clearly labelled `fallback: true`.

### 6.4 Access-grant workflow (ADMIN)

`POST /api/documents/{id}/permissions` (role) → `document_service` inserts
the row **and** pushes `allowed_roles` into the existing Qdrant points via a
payload-only update (`set_payload` — no re-embedding) → the grant is
immediately searchable, not just visible in listings. Revocation mirrors it.

---

## 7. Module Description

### 7.1 Backend modules

| Module | Responsibility | Interacts with |
|---|---|---|
| `app/main.py` | App assembly: CORS (localhost:3000), `/api` router, lifespan logging | `core/config`, `api/routes` |
| `app/api/*` | HTTP endpoints (24 routes, §10.1), auth dependencies | `app/services/*`, `app/models/*`, `app/schemas/*` |
| `app/core/config.py` | Typed env settings (DB, Qdrant, LLM, embeddings, chunking, JWT, confidence weights) | pydantic-settings ← `.env` |
| `app/core/security.py` | bcrypt hashing; JWT issue/verify (`HS256`, 1440 min) | passlib, python-jose |
| `app/database/` | Lazy engine + session factory | SQLAlchemy ← `DATABASE_URL` |
| `app/models/` | 14 tables (§5), `role_permissions` association, enums | Alembic migrations |
| `app/services/auth_service.py` | Register (always EMPLOYEE), login, `/me` | models, security |
| `app/services/document_service.py` | **The** visibility policy: owner ∨ elevated ∨ grant; grant CRUD | models, vector_store (role sync) |
| `app/services/extraction_service.py` | Background lifecycle `UPLOADED→PROCESSING→COMPLETED/FAILED`; commits `processing_progress`/`processing_stage` at each phase for the UI | ingestion/*, embeddings factory, vector_store |
| `app/services/storage.py` | UUID-named file persistence, safe delete | filesystem (`STORAGE_DIR`) |
| `app/services/chat_service.py` | Conversation/message CRUD, ownership → 404, sequence ordering | models |
| `app/services/admin_service.py` | Stats aggregation (documents/users/queries/confidence/agent stats), role changes | models |
| `app/services/llm/` | `LLMProvider` interface + 4 providers (factory selects via `LLM_PROVIDER`) | httpx → Ollama/OpenAI/Gemini |
| `app/services/embeddings/` | `EmbeddingProvider` interface + 2 providers (384-dim) | sentence-transformers / hash |
| `app/services/rag/baseline.py` | Spec §21 baseline: query → vector search → LLM → answer (no verification); still RBAC-filtered | vector_store, llm |
| `app/services/rag/amm_rag.py` | Proposed pipeline: runs the compiled graph, times it, maps final state → typed `AmmRagAnswer` | agents/graph |
| `app/agents/graph.py` | LangGraph `StateGraph`: 8 nodes, conditional confidence routing, compiled once | all agent nodes |
| `app/agents/verification.py` | Confidence formula over retrieval score, agreement, source quality, coverage (+ weights from Settings) | Settings |
| `app/agents/contradiction_detection.py` | Deterministic numeric-claim comparison across documents; flags conflicting numbers | retrieval results |
| `app/retrieval/vector_store.py` | Collection mgmt, batched upsert with payload, filtered similarity search, delete-by-doc, `set_payload` role sync | Qdrant |
| `app/ingestion/validation.py` | Two-layer upload validation (extension + magic bytes) | — |
| `app/ingestion/pipeline.py` | `file_type → extractor` dispatch table (one line to add a format) | extractors/* |
| `app/ingestion/chunking.py` | Word/line-boundary re-chunking ≤1000 chars, 150 overlap | — |
| `app/ingestion/ocr.py` | Tesseract wrapper; `OCR_ENABLED` gate | tesseract binary |
| `app/evaluation/` | Harness: ingest 5 sample docs, run 8 questions through both pipelines, write `report.json`/`report.md`. **Warning:** each run deletes and re-ingests *the evaluation user's* documents (DB rows + Qdrant points); other users' documents are untouched, and `data/evaluation/report.json` is gitignored | everything above |
| `app/api/deps.py` | `current_user` (JWT decode) and `require_role(*roles)` FastAPI dependencies | security, models |

### 7.2 Frontend modules

| Module | Responsibility |
|---|---|
| `lib/api.ts` | Single typed client for all endpoints; base URL from `NEXT_PUBLIC_API_BASE_URL` (fallback `http://localhost:8000`); converts HTTP/network failures into readable `ApiError` messages |
| `lib/auth-context.tsx` | React context holding JWT + profile, persisted in `localStorage`; bootstraps from `/api/auth/me` |
| `lib/use-require-auth.ts` | Shared guard: shows spinner while validating, redirects to `/login` if absent |
| `app/chat/page.tsx` | Main UX: rail + thread + composer (Adaptive/Baseline `<select>`), suggestion cards, send logic, conversation load/delete, Explain-button state (per-message cache + loading), error toasts |
| `app/documents/page.tsx` | Upload handler (sequential per-file, batch-wide % ), 1.5-second polling while processing, delete, reindex, admin access panel |
| `components/MessageBubble.tsx` | Answer rendering with citations/confidence + the Explain button and its inline expansion (model chip, offline-fallback note) |
| `app/admin/page.tsx` | Stat cards (CountUp), ingestion-status breakdown, most-queried docs/modalities, agent execution table, user→role dropdown |
| `components/ExplanationPanel.tsx` | Renders `explanation` + `agent_trace` ("Why this answer?") |
| `components/ChatSidebar.tsx` | Conversations list, active state, hover-revealed delete, mobile drawer variant |
| `components/icons.tsx` | Zero-dependency SVG icon set incl. `LogoMark` (brand mark used in nav, auth pages, chat hero) |
| `globals.css` | Design system: cool stone/verdigris tokens, serif headings, semantic confidence colors (verdigris/amber/rust), component classes in `@layer components` (`.card`, `.input`, `.select`, `.pill`…), responsive helpers |

---

## 8. Installation and Setup

> All commands below were **executed and verified on this machine**
> (Windows + VS Code, Docker Desktop running). POSIX/macOS variants given
> where they differ.

### 8.1 Prerequisites

| Requirement | Check | Notes |
|---|---|---|
| Python 3.12+ | `python --version` | venv supported (`.venv` ships with installs here) |
| Node.js 20+ | `node --version` | |
| Docker Desktop | `docker ps` | Infra containers; skip if installing Postgres/Qdrant/Redis natively |
| Tesseract OCR | `tesseract --version` | Required only for scanned PDFs/images |
| Ollama + a model | `ollama list` | `ollama pull llama3.1` (or set another `LLM_MODEL`) |
| ~5 GB free disk | — | `sentence-transformers`/`torch` |

### 8.2 Start infrastructure (Docker)

```bash
docker compose up -d postgres qdrant redis
```

This starts **only the data services** (recommended when also running the
backend/frontend locally — naming the services avoids binding the
containerized backend/frontend over your local ones on :8000/:3000):

| Container | Host ports | Volumes |
|---|---|---|
| postgres (16-alpine) | **5433**→5432 | `postgres_data` |
| qdrant (v1.11.3) | 6333, 6334 | `qdrant_data` |
| redis (7-alpine) | 6379 | `redis_data` |

The compose `backend` service runs `alembic upgrade head && uvicorn …` on
start; for local development you run those yourself (next step). Ollama is
deliberately **not** in the compose file — run it on the host.

### 8.3 Backend

```bash
cd backend
python -m venv .venv            # first run only (already present in this checkout)

# Windows (VS Code / PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt # first run only
alembic upgrade head            # creates 14 app tables (+ alembic_version = 15 in psql \dt) + seeds the 6 starter roles
uvicorn app.main:app --reload
```

If PowerShell execution policy blocks activation, run without it:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Verify: `Invoke-RestMethod http://localhost:8000/api/health` →
`{"status":"ok", …}`. Interactive API docs: <http://localhost:8000/docs>.

### 8.4 Frontend (second VS Code terminal)

```bash
cd frontend
npm install            # first run only
cp .env.local.example .env.local   # if missing; already present in this checkout
npm run dev
```

Open **<http://localhost:3000>`** — `/` redirects to `/login` or `/chat`.

### 8.5 LLM backend (if not running)

```bash
ollama serve           # if not already running as a service
ollama pull llama3.1   # matches LLM_MODEL in backend/.env
```

### 8.6 Run the test suite

```bash
cd backend
# Windows: .\.venv\Scripts\python.exe -m pytest
pytest                 # requires database amm_rag_test to exist
```

Expected: **161 passed** (verified on this machine). Create the test DB once
if needed: `createdb amm_rag_test` (or via `docker exec … psql -c "CREATE DATABASE amm_rag_test;"`).

### 8.7 Frontend quality gates

```bash
cd frontend
npx tsc --noEmit   # type check  → exit 0
npx eslint         # lint        → exit 0
npm run build      # production build → all 9 routes generated
```

### 8.8 Promote the first ADMIN (one-time)

Registration can only create EMPLOYEE, so bootstrap once with a direct DB
write, then **log out and back in** (the JWT carries the role):

```bash
docker exec -it amm-rag-final-v4-postgres-1 psql -U postgres -d amm_rag \
  -c "UPDATE users SET role_id = (SELECT id FROM roles WHERE name='ADMIN') WHERE email='you@example.com';"
```

(README's native-Postgres equivalent uses `sudo -u postgres psql` — not
applicable on Windows.)

### 8.9 End-to-end smoke test (curl)

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"testpass123","full_name":"You"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer $TOKEN" -F "file=@/path/to/some.pdf"

curl -X POST http://localhost:8000/api/chat/query \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"query":"What does this document say?"}'

# Same question through the baseline pipeline for comparison
curl -X POST http://localhost:8000/api/chat/query \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"query":"What does this document say?","pipeline":"baseline"}'

# Explain the answer with the configured LLM (llama via Ollama).
# <message_id> is the assistant message id from the query response above.
curl -X POST http://localhost:8000/api/chat/messages/<message_id>/explain \
  -H "Authorization: Bearer $TOKEN"
# → {"explanation": "…", "model": "ollama:llama3.1", "fallback": false}
# (a live run of exactly this call returned a real llama3.1 explanation in ~24 s)

# While a document ingests, GET /api/documents/<id> exposes live progress:
# → {"status": "PROCESSING", "processing_progress": 60,
#    "processing_stage": "Generating embeddings", …}
```

### 8.10 Full-stack Docker (alternative)

```bash
cp .env.example .env
docker compose up --build
```

> **Verification note (honest status):** the three infra services *have* been
> run via Docker Compose on this machine (they are running now). The full
> `docker compose up --build` for the `backend`/`frontend` images has **not**
> been executed here — the README states the same (composed during a build
> without a Docker daemon). Validate it before relying on it.

### 8.11 Shutting down

```bash
# Stop local dev servers: Ctrl+C in each VS Code terminal
docker compose stop      # stop infra, keep data
docker compose down -v   # stop AND delete volumes (destroys data — deliberate action)
```

---

## 9. Configuration

> **Security:** this document never prints secret values. `.env` /
> `backend/.env` are gitignored; `.env.example` contains only placeholders.
> Never commit real `.env` files or paste secrets into chat/tickets.

### 9.1 Configuration files

| File | Consumed by | Purpose |
|---|---|---|
| `.env.example` (root) | copied to `.env` | Template for every backend variable |
| `backend/.env` | pydantic-settings (`Settings(env_file=".env")`) | Local backend config (in this checkout: Postgres at `127.0.0.1:5433`) |
| `frontend/.env.local` | Next.js (build/runtime) | `NEXT_PUBLIC_API_BASE_URL` |
| `frontend/.env.local.example` | — | Template for the above |
| `docker-compose.yml` | Docker Compose | Service definitions; `backend` overrides `DATABASE_URL`/`QDRANT_URL`/`REDIS_URL` to container hostnames and reads root `.env` if present |
| `backend/alembic.ini` + `alembic/env.py` | Alembic | Migration location + DB URL (reuses `get_settings()`) |
| `backend/pytest.ini` | pytest | Deprecation-warning filters for `jose`/`passlib` |
| `frontend/next.config.ts` | Next.js | `devIndicators: false` |

### 9.2 Backend environment variables

All read by `app/core/config.py` (defaults shown are the code defaults;
`.env.example` may differ where noted).

| Variable | Example / default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg2://<user>:<password>@127.0.0.1:5433/amm_rag` | SQLAlchemy URL (code default port 5432; local Docker uses 5433; same `<user>:<password>` as the compose Postgres service) |
| `QDRANT_URL` | `http://localhost:6333` | Vector store endpoint |
| `QDRANT_API_KEY` | *(empty)* | Optional Qdrant Cloud auth |
| `QDRANT_COLLECTION` | `enterprise_knowledge` | Collection name |
| `REDIS_URL` | `redis://localhost:6379/0` | Reserved for future Celery; not yet used at runtime |
| `LLM_PROVIDER` | `ollama` | Provider switch: `ollama` / `openai_compatible` / `gemini` / `template` |
| `LLM_BASE_URL` | `http://localhost:11434` | Ollama (or compatible endpoint) base URL |
| `LLM_API_KEY` | *(empty for Ollama)* | Required for `openai_compatible` / `gemini` |
| `LLM_MODEL` | `llama3.1` | Model name |
| `EMBEDDING_PROVIDER` | `sentence_transformers` | Or `local_hash` (offline, non-semantic — tests only) |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Hugging Face model id |
| `EMBEDDING_DIMENSION` | `384` | Vector size |
| `CHUNK_MAX_CHARS` | `1000` | Max chunk size before re-splitting |
| `CHUNK_OVERLAP_CHARS` | `150` | Overlap between split chunks |
| `JWT_SECRET` | **placeholder in repo — replace with a long random value** | HMAC signing key; treat as secret, never commit real value |
| `JWT_ALGORITHM` / `JWT_EXPIRE_MINUTES` | `HS256` / `1440` | Token format and lifetime (24 h) |
| `OCR_ENABLED` | `true` | Tesseract OCR fallback toggle |
| `MAX_UPLOAD_SIZE_MB` | `50` | Upload cap enforced while streaming |
| `ALLOWED_UPLOAD_EXTENSIONS` | `.pdf .docx .pptx .xlsx .txt .md .png .jpg .jpeg` | Extension allow-list |
| `STORAGE_DIR` | `./storage/documents` | Upload directory (gitignored) |
| `CORS_ORIGINS` | `["http://localhost:3000","http://127.0.0.1:3000"]` | Allowed browser origins |
| `APP_NAME` / `APP_ENV` / `API_V1_PREFIX` / `DEBUG` | `Adaptive Multi-Agent Multimodal RAG Platform` / `development` / `/api` / `true` | App metadata |
| `CONFIDENCE_WEIGHT_RETRIEVAL` | `0.35` | Confidence formula weight |
| `CONFIDENCE_WEIGHT_AGREEMENT` | `0.25` | ″ |
| `CONFIDENCE_WEIGHT_SOURCE_QUALITY` | `0.20` | ″ |
| `CONFIDENCE_WEIGHT_COVERAGE` | `0.20` | ″ |
| `CONFIDENCE_HIGH_THRESHOLD` / `CONFIDENCE_MEDIUM_THRESHOLD` | `0.85` / `0.65` | Evidence-quality gates |

**Test-suite overrides (not secrets):** `tests/conftest.py` temporarily sets
`EMBEDDING_PROVIDER=local_hash` and `LLM_PROVIDER=template` so tests never
need network/keys, and points the engine at database `amm_rag_test`.

### 9.3 Frontend environment variables

| Variable | Value in this checkout | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` | Backend base URL used by `lib/api.ts` (falls back to `http://localhost:8000` if unset) |

### 9.4 API keys

The **default configuration requires no external API keys** (local Ollama +
locally cached embedding model). Keys are needed only if you switch
providers: `LLM_API_KEY` for `openai_compatible`/`gemini`, optional
`QDRANT_API_KEY` for Qdrant Cloud. Inject them via `.env` (local) or your
deployment platform's secret store — never through source code.

---

## 10. Features and Functionality

### 10.1 API surface (24 routes — implemented)

| Method & path | Purpose | Auth |
|---|---|---|
| `GET /api/health` | Liveness + app metadata | public |
| `POST /api/auth/register` | Create account (always EMPLOYEE) → JWT | public |
| `POST /api/auth/login` | OAuth2 password flow → JWT | public |
| `GET /api/auth/me` | Current profile | JWT |
| `POST /api/auth/logout` | Cookie/echo logout (stateless — see §13) | JWT |
| `POST /api/documents/upload` | Upload + queue processing | JWT |
| `GET /api/documents` | List visible documents (owner/elevated/grant) | JWT |
| `GET /api/documents/{id}` | Document detail | JWT |
| `GET /api/documents/{id}/chunks` | Extracted chunks + `has_embedding` flags | JWT |
| `DELETE /api/documents/{id}` | Delete row + file + Qdrant points | JWT (owner/elevated) |
| `POST /api/documents/{id}/reindex` | Clear old chunks/vectors, re-run pipeline | JWT (owner/elevated) |
| `POST /api/documents/{id}/permissions` | Grant a role access (syncs to Qdrant) | ADMIN |
| `GET /api/documents/{id}/permissions` | List grants | ADMIN |
| `DELETE /api/documents/{id}/permissions/{pid}` | Revoke grant | ADMIN |
| `POST /api/search` | Raw vector retrieval (no LLM) | JWT |
| `POST /api/chat/query` | Ask a question (`pipeline`: `amm_rag`\|`baseline`) | JWT |
| `POST /api/chat/messages/{message_id}/explain` | Explain an answer in plain language via the configured LLM (llama via Ollama); returns a labelled structural fallback when no model is reachable | JWT |
| `GET /api/chat/conversations` | Own conversations (most recent first) | JWT |
| `GET /api/chat/conversations/{id}` | Ordered messages | owner/elevated (404 otherwise) |
| `DELETE /api/chat/conversations/{id}` | Delete conversation + messages | owner (404 otherwise) |
| `GET /api/admin/users` | User listing with roles | ADMIN |
| `PATCH /api/admin/users/{id}/role` | Change a user's role | ADMIN |
| `GET /api/admin/roles` | Role catalog | ADMIN |
| `GET /api/admin/stats` | Analytics aggregation | ADMIN |

### 10.2 Implemented frontend features

- **Authentication screens** — branded split layout (`AuthShell`), inline
  error display, show-password toggle, redirect into the app on success.
- **Chat** — conversation sidebar (select, new chat, hover-delete with
  confirm + toast; slide-in drawer with hamburger below `md`), message thread
  with **citations** (file, page, score), **confidence badge** with semantic
  colors, **pipeline selector** (Adaptive = `amm_rag`, Baseline = `baseline`),
  suggestion cards, Enter-to-send / Shift+Enter newline, thinking animation,
  honest error banners (e.g. backend unreachable), and an **Explain** button
  per answer that asks the configured LLM (llama via Ollama by default) for a
  plain-language explanation, shown inline with a model chip — or a labelled
  structural fallback when no model is reachable.
- **"Why this answer?" panel** — confidence, evidence quality, retrieval
  strategy, modalities searched, source count, and the full per-agent
  execution trace (hidden below `lg` on narrow screens).
- **Documents** — drag-and-drop upload with a **determinate upload %**
  (XHR progress events), then a **stage-by-stage processing bar** on each
  card (queued → extracting → chunking → embedding → indexing → completed,
  reported by the pipeline into `documents.processing_progress` /
  `processing_stage`) polled every 1.5 s, delete, reindex, admin "Manage
  access" panel to grant/revoke roles.
- **Admin dashboard** — stat cards (animated counters), ingestion-status
  breakdown, most-queried documents and modalities, per-agent execution
  table (avg latency, completed/failed), user table with inline role changes
  (own row disabled).
- **Responsive design** — verified at 390/768/1024/1440 px: icon-only nav
  pills below 520 px, drawer navigation below `md`, document-card actions
  wrap on phones, no horizontal overflow.
- **Design system** — cool stone/verdigris palette, serif headings over
  system sans, glow/spotlight effects (zero-dependency helpers).

### 10.3 Planned (explicitly NOT implemented — do not assume these work)

| Planned item | Current state |
|---|---|
| Celery + Redis async ingestion | Packages installed & composed, but ingestion runs via FastAPI `BackgroundTasks` |
| Semantic (prose-level) contradiction detection | Only numeric-claim conflicts are detected |
| LLM-as-judge evaluation metrics | Answer-relevance & hallucination are labelled **PROXY** (keyword/citation-based) |
| First-admin seed/setup script | Promote via direct SQL (§8.8) |
| Server-side JWT revocation | Stateless JWT — logout cannot invalidate a live token |
| `docs/` diagrams, `docker/` helpers | Empty placeholders |
| Roadmap phases "Planned" entries in README | Tracked, not built |

---

## 11. Data Flow

### 11.1 Storage overview

| Store | Tables / collections | Accessed by |
|---|---|---|
| PostgreSQL | `roles`, `permissions`, `role_permissions`, `users`, `documents`, `document_permissions`, `document_chunks`, `conversations`, `messages`, `feedback`, `query_logs`, `retrieval_logs`, `verification_results`, `agent_executions` | SQLAlchemy via services |
| Qdrant | collection `enterprise_knowledge` — one point per chunk: vector (384-d) + payload (`document_id`, `chunk_id`, `file_name`, `page/slide/sheet`, `modality`, `owner_id`, `allowed_roles`) | `vector_store.py` only |
| Filesystem | `storage/documents/<uuid>.<ext>` (original filename kept only in the DB row) | `storage.py` |
| localStorage (browser) | JWT + user profile | `auth-context.tsx` |

### 11.2 Query-time data movement

```
User query
  → POST /api/chat/query (JWT)
  → chat.py: authenticate → resolve conversation (404 if not owned)
  → graph.invoke(RAGState)
      → rules: intent + modalities                       (no I/O)
      → Qdrant search: filter = (owner ∨ elevated ∨ role grant) ∧ modalities
            └── top_k chunks + scores returned
      → confidence computation (pure function of retrieved set)
      → [medium] one widened retry → Qdrant search again
      → Ollama /api/generate  (only if quality ≥ medium)
            └── prompt = instruction + retrieved chunks (+ contradiction notice)
  → Postgres writes: 2 message rows, query_logs, verification_results,
                     agent_executions (one row per agent node)
  → HTTP 200 {answer, citations[], confidence_score, explanation, agent_trace}
```

**Failure branches:** Qdrant unreachable → `amm_rag` returns HTTP 200 with an
honest "Search is temporarily unavailable" message (the baseline returns
HTTP 503 — by design, the two pipelines degrade differently); LLM unreachable
→ same honest-message pattern; embedding model unavailable at ingestion →
chunks stored with `has_embedding: false` + `processing_notes`.

### 11.3 External API interactions

| Direction | Endpoint | When |
|---|---|---|
| → Ollama | `POST /api/generate`, `POST /api/embeddings`, `GET /api/tags` | Every LLM answer (embeddings only if that provider is selected) |
| → Hugging Face | model snapshot download | First use of `sentence_transformers` (then cached in `~/.cache/huggingface`) |
| → Tesseract (local binary) | CLI invocation | Scanned PDF pages / image uploads when `OCR_ENABLED=true` |
| ← Browser | Bearer-JWT REST calls to `:8000` | All frontend activity |

### 11.4 Database operations by feature

- **Register:** INSERT `users` (+ SELECT `roles` for EMPLOYEE id).
- **Upload:** INSERT `documents` (status `UPLOADED`, stage "Queued") →
  background task UPDATEs `status`/`processing_progress`/`processing_stage`
  at every phase (committed per stage so polling sees it live) → INSERT
  `document_chunks` (batch) → Qdrant bulk upsert. **Reindex** resets
  progress to 0 first (progress is monotonic within a run).
- **Query:** SELECT/INSERT `conversations`/`messages`, INSERT 3 log tables.
- **Grant:** INSERT/DELETE `document_permissions` + UPDATE
  `document_chunks.allowed_roles` + Qdrant `set_payload` (no re-embedding).
- **Delete document:** DELETE `documents` (chunks cascade) + filesystem unlink
  + Qdrant delete-by-filter (Postgres deletion proceeds even if Qdrant is down).
- **Admin stats:** aggregated `GROUP BY` queries (incl. a `CASE`-conditional
  count for per-agent stats); no extra tracking tables — analytics are
  computed from rows earlier phases already write.

---

## 12. Testing and Validation

### 12.1 Backend test suite — **161 tests** (verified: full run passes)

| Test file | Covers |
|---|---|
| `test_auth.py` | Register, duplicate email 409, bcrypt hashing, login/me/logout, garbage tokens |
| `test_rbac.py` | `require_role` allow/deny, self-elevation rejection |
| `test_documents.py` | Upload formats, disallowed extension, magic-byte mismatch → FAILED, size, ownership 404s, chunks endpoint, reindex, **processing-progress stages (queued → 100%, reindex rewind)** |
| `test_extraction.py` | Every format, OCR fallback, corrupt-file → FAILED, provenance (page/slide/sheet/section) |
| `test_chunking.py` | Size bounds, word/line-boundary splits, overlap sharing |
| `test_embeddings.py` | Provider interface, graceful `EmbeddingModelUnavailableError` |
| `test_vector_store.py` | Upsert/search/delete, **query-time authorization filter** (adversarial timing proof) |
| `test_search.py` | `/api/search` authorization end-to-end via HTTP |
| `test_llm_providers.py` | All providers' clean-failure paths (unreachable Ollama, bad endpoint, invalid key) |
| `test_agents.py` | Classifier, modality mapping, confidence formula (incl. coverage-large-top_k regression), full graph runs, infra-vs-no-evidence distinction, retry logic (`retrieval_attempts=2`) |
| `test_chat.py` | Conversation persistence/continuation, cross-user 404s, **conversation deletion + isolation**, **Explain endpoint (llama/LLM explanation, history lookup, offline fallback)** |
| `test_contradiction_detection.py` | Numeric-claim matching, false-positive guards (word-overlap bug regression, truncation bug regression) |
| `test_contradiction_response.py` | Contradictions disclosed in answers and safe fallback; infra error takes priority |
| `test_admin.py` / `test_admin_stats.py` | Role changes, permission grant→searchable proof, stats aggregation |
| `test_permissions.py` | Grant/list/revoke + Qdrant payload sync |
| `test_evaluation_metrics.py` | Metric functions (REAL vs PROXY labelling) |
| `test_health.py` | `/api/health` |

**Test strategy** (`tests/conftest.py`): runs against a **real PostgreSQL**
database `amm_rag_test` (derived from `DATABASE_URL` by substituting the DB
name) and a **real Qdrant**; temp per-run upload directory; forces
`EMBEDDING_PROVIDER=local_hash` and `LLM_PROVIDER=template` fixtures so the
suite is deterministic and offline. This machine also carries a
historical fix worth noting: SQLAlchemy's `str(URL)` renders passwords as
`***`, so the test URL object is passed through directly (otherwise every
test authenticated with a literal `***` password).

### 12.2 Running and interpreting tests

```bash
cd backend
pytest            # 161 passed expected (~130 s on this machine)
pytest -v         # per-test detail
pytest tests/test_chat.py -k deletion   # subset
```

### 12.3 Frontend validation

```bash
cd frontend
npx tsc --noEmit && npx eslint && npm run build
```

All three exit 0 on the current tree (verified after the latest edits; build
generates all 9 routes).

### 12.4 Live end-to-end validation performed

Items 1–8 were exercised **against the running application in a real
browser**; items 9–10 were exercised **against a live uvicorn server over
HTTP** (same app, same database), both not just unit tests:

1. Register → login → JWT session established.
2. PDF upload → status reaches `COMPLETED`, `processing_error: null`.
3. Chat question → real LLM answer with **8 page-level citations**
   (Qdrant 200 + Ollama 200 confirmed in server logs).
4. Conversation delete → `DELETE … → 204`, row disappears from sidebar.
5. Pipeline switch (`amm_rag` vs `baseline`) from the composer selector.
6. Admin flow (temporarily promoted test account): stats page renders,
   role dropdowns and document access panel function — account demoted back.
7. Responsive checks at 390/768/1024/1440 px; zero page-level horizontal overflow.
8. Infra + app health: `/api/health` → 200; frontend serves `/login` → 200.
9. **Upload progress lifecycle** — upload response carried
   `status=UPLOADED, progress 0%, stage "Queued for processing"`; polls
   returned `PROCESSING 60% "Generating embeddings"`, ending
   `COMPLETED 100% "Completed"` (test document deleted afterwards).
10. **Explain with a real model** — this machine's Ollama answered the
    explain endpoint with `model: "ollama:llama3.1", fallback: false` and a
    genuine multi-paragraph explanation referencing the cited file and its
    retrieval score (~24 s, llama3.1 on CPU); the offline fallback path is
    covered by `test_chat.py::test_explain_falls_back_honestly_when_no_model_is_reachable`.

### 12.5 Degradation validation (design-level)

Per README §8.10 and corresponding tests: unreachable Qdrant/LLM produce
honest messages rather than crashes; missing Tesseract only affects OCR'd
content; un-downloadable embedding models still store chunks with explanatory
notes. Tests exist for the infra-failure-vs-empty-result distinction
(`test_agents.py`).

### 12.6 Recorded evidence (`evidence/`)

A fully reproducible evidence collection lives in `evidence/` (118 files;
`evidence/MANIFEST.md` lists each file's purpose, the exact command that
produced it, its timestamp and its SHA-256; `evidence/README.md` carries the
honest limits; defective artifacts from an earlier attempt are kept in
`evidence/_quarantine/` with explanations). Everything below was produced by
commands actually run against this code on 2026-10-20/21 with the **real
providers** (`sentence_transformers` + `BAAI/bge-small-en-v1.5` embeddings,
`ollama:llama3.1`) unless stated otherwise:

| Area | Recorded result | Artifact |
|---|---|---|
| Test suite | 161 passed, exit 0 (final recount matches) | `evidence/02_tests/` |
| Database | 7 migrations, head `e3f1a2b4c5d6`; 14 app tables; 6 seeded roles; real rows sampled after pipeline runs | `evidence/03_database/` |
| Ingestion | 7/7 accepted format categories reached `COMPLETED` with chunks; OCR proof (pixel-only text became searchable chunks); validation rejects: 400 bad extension, 400 empty, FAILED content mismatch, 413 oversized | `evidence/04_ingestion/` |
| Access control | grant → searchable → revoke proven end-to-end; Qdrant `allowed_roles` payload `[] → ["EMPLOYEE"] → []`; MANAGER gets 403 on delete/reindex/grant; non-admin gets 403 on `/api/admin/users` | `evidence/05_access_control/` |
| Agent pipeline | All confidence routes reached live: **high (0.865)**, **medium retry** (`top_k` 5→10, `attempts: 2`), **safe_fallback** (~200 ms, no LLM call); the leave-policy contradiction (20 vs 15 days) was flagged and disclosed; the compiled graph was exported via `get_graph().draw_mermaid()` | `evidence/06_agent_pipeline/` |
| Evaluation (2 consecutive runs) | REAL metrics bit-for-bit identical across runs; **baseline 0.500 / 0.875 / 0.500 vs AMM-RAG 0.291 / 0.750 / 0.291** (precision / recall@3 / citation correctness) | `evidence/07_evaluation/` |
| DB pool stress | 25 concurrent `GET /api/documents`: **25/25 succeeded**, avg 2,614 ms, peak 2,806 ms | `evidence/10_figures/10a_db_stress.json` |
| Chunking | 1,758 live chunks, max 999 chars ≤ the configured 1000-char limit, 0 over limit | `evidence/10_figures/10b_chunk_sizes.json` |
| Frontend | 7 Playwright screenshots against the production build, content verified by OCR — including the withheld-answer screen that discloses the 20-vs-15-day contradiction in the UI | `evidence/09_frontend/` |
| Paper figures | fig1–fig5 (PNG 200 dpi + SVG), built from the saved JSON by `evidence/10_figures/make_figures.py` | `evidence/10_figures/` |

The provider note matters when citing these numbers: with the offline
stand-ins (`local_hash` + `template`) AMM-RAG outscores baseline on the REAL
retrieval metrics; with the real providers the ordering flips (§13.1.15).
Both results are recorded; neither is hidden.

---

## 13. Limitations and Future Enhancements

### 13.1 Current limitations (implemented-but-limited)

1. **Numeric-only contradiction detection.** Prose conflicts without a shared
   number ("remote work is discouraged" vs. "encouraged") are not caught —
   would require semantic comparison (an LLM call).
2. **No bootstrap path for the first ADMIN.** Registration always yields
   EMPLOYEE by design; the first admin requires a one-time SQL promotion
   (§8.8). A seed script / first-run wizard is the realistic fix.
3. **Stateless JWT logout.** Tokens cannot be revoked before their 24-hour
   expiry (no server-side session store). Redis is already provisioned —
   revocation could piggyback on it.
4. **Ingestion runs in-process** via FastAPI `BackgroundTasks`. Under heavy
   upload load a real queue (Celery + Redis — already in `requirements.txt`
   and compose) would isolate and scale processing.
5. **Evaluation proxies.** Answer-relevance and hallucination-rate metrics are
   keyword/citation-based stand-ins, explicitly labelled PROXY in
   `app/evaluation/metrics.py`; a real LLM-as-judge needs reliable LLM access
   to build and validate.
6. **Small demo corpus** (5 sample documents) reduces retrieval selectivity
   during evaluation — a property of the demo, not of the retrieval logic.
7. **Offline stand-ins in tests/demos** (`local_hash`, `template`) are
   explicitly non-AI; never treat their outputs as representative of real
   retrieval/answer quality.
8. **Role→permission model is coarse.** Grants are role-scoped (no per-user
   sharing), matching the spec's RBAC design.
9. **README status drift.** The README's test-count figures lag the real
   suite (161 tests as of this revision — Explain-endpoint and
   processing-progress tests added since); trust the suite output over
   the prose.
10. **Empty placeholder folders** (`docs/`, `docker/`, `verification/`,
    `personalization/`, `explainability/`) — spec-named scaffolding whose
    real logic lives elsewhere (agents/), plus missing diagrams.
11. **Full-stack `docker compose up --build` unverified** on this machine
    (infra services verified; app images not built here).
12. **No LICENSE / CI pipeline** in the repository.
13. **Explain is synchronous and non-streaming.** A cold `llama3.1` call
    took ~24 s in live verification; the frontend waits with a labelled
    spinner rather than streaming tokens, and nothing is cached server-side
    (the frontend only caches per message). Streaming and/or a server-side
    cache would improve perceived latency.
14. **No minimum-similarity threshold in retrieval.** Qdrant's
    nearest-neighbour search always returns `top_k` chunks, however off-topic.
    Demonstrated live: the "office dress code" question — a topic absent from
    every ingested document — reached confidence **0.865 (high)** and was
    answered from confidently-scored but irrelevant chunks
    (`evidence/06_agent_pipeline/06d_per_question_table.md`). The evaluation
    harness catches this case (it expects zero citations); the API itself does
    not refuse. A similarity floor or an evidence-coverage sanity check would
    close it.
15. **With real providers, the adaptive pipeline trades retrieval precision
    for safety.** Across two full evaluation runs with real embeddings + LLM,
    baseline beat AMM-RAG on the REAL retrieval metrics (precision 0.500 vs
    0.291, recall@3 0.875 vs 0.750, citation correctness 0.500 vs 0.291 —
    identical in both runs). The mechanism is visible in the per-case data: the
    medium-confidence retry widens `top_k` 5→10 (more off-target chunks in the
    scored set) and the confidence gate withholds the contradiction-heavy
    answers (counted as misses by retrieval recall). The earlier
    offline-provider ordering was the opposite; both are recorded in
    `evidence/07_evaluation/07c_reproducibility.md`.

### 13.2 Future enhancements (realistic, prioritized)

| Priority | Enhancement | Why it's realistic |
|---|---|---|
| 1 | First-run admin seed script | Small; removes the only manual DB step |
| 2 | Wire Celery worker for ingestion | Dependencies already installed/composed |
| 3 | Redis-backed token revocation | Redis already provisioned |
| 4 | LLM-judge evaluation metrics | `LLMProvider` abstraction makes swapping the judge a config change |
| 5 | Semantic contradiction detection | Contained change inside `contradiction_detection.py` (keep numeric path deterministic) |
| 6 | Chunk-quality tuning (targeted clause retrieval) | Configuration + chunking heuristics; no architecture change |
| 7 | CI workflow (pytest + tsc + eslint + build) | All commands already exit cleanly |
| 8 | Architecture diagrams in `docs/` | Folder already reserved |
| 9 | Feedback loop (`feedback` table exists, unused) | Endpoints/UI on top of an existing schema |
| 10 | Minimum-similarity threshold in Qdrant retrieval | Direct fix for the no-evidence-answer finding (§13.1.14); one config knob + one filter clause |
| 11 | Re-tune the widened-retry strategy | The `top_k`×2 retry lowers precision with real embeddings (§13.1.15); alternatives include re-ranking instead of widening |

---

## 14. Conclusion

AMM-RAG is a **complete, working full-stack application**, not a prototype
mockup: 24 API endpoints, a compiled LangGraph multi-agent pipeline with
conditional confidence routing, dual persistence (PostgreSQL + Qdrant) under
a single consistently-enforced authorization policy, a real Next.js frontend
covering authentication, chat with citations/explanation, document
management and admin analytics, and a 161-test suite that passes against
real Postgres and real Qdrant.

Its distinguishing value is **trust**: answers are access-scoped at retrieval
time, carry page-level citations, come with a confidence score computed from
measurable signals (not LLM self-assessment), and expose a per-agent trace —
and when the system cannot stand behind an answer, it declines with an
honest explanation instead of guessing.

**Useful applications:** enterprise knowledge assistants, policy/Q&A bots
over internal documents, compliance and HR portals where answers must be
auditable, and as a reference implementation of confidence-aware,
explainable RAG.

**Verification status of this documentation:** every path, command, version,
endpoint, table name, and configuration key above was read from this
repository or executed on this machine (health checks, migrations, test
suite, frontend gates, and live browser flows). Known gaps — unverified
full-stack Docker build, missing LICENSE/CI, empty placeholder folders, and
README test-count drift — are stated explicitly in §13 rather than glossed
over. Planned features are labelled as planned throughout §10.3. The full
recorded proof — every command, its raw output, and file hashes — lives in
`evidence/` (118 files with a SHA-256 manifest), including the unflattering
results (§13.1.14–15), which are reported rather than hidden.
