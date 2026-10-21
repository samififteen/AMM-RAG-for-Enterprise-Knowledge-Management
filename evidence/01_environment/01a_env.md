# Environment Evidence (verified re-collection)

Collected: 2026-10-20 ~18:07 +05:30, by the takeover agent, against the running machine.
NOTE: source unmodified — verified via git (`git diff` empty, HEAD = `451d794`);
see `../CHANGES_BY_PREVIOUS_AGENT.md` and `source_change_check.txt` in this folder.

## Python version

```
CMD: backend/.venv/Scripts/python.exe --version
Python 3.12.1
```

## Key pinned packages

```
CMD: backend/.venv/Scripts/python.exe -m pip list   (filtered to project-relevant)
alembic               1.13.2
celery                5.4.0
fastapi               0.115.0
httpx                 0.27.2
langchain-core        0.3.6
langgraph             0.2.28
openpyxl              3.1.5
passlib               1.7.4
pillow                10.4.0
pydantic              2.9.2
PyMuPDF               1.24.10
pytesseract           0.3.13
pytest                8.3.3
python-docx           1.1.2
python-jose           3.3.0
python-pptx           0.6.23
qdrant-client         1.11.2
redis                 5.0.8
sentence-transformers 3.1.1
SQLAlchemy            2.0.35
uvicorn               0.30.6
```

Full freeze: `01b_pip_freeze.txt` (CMD: `pip freeze`, same venv).

## PostgreSQL

```
CMD: psql --version
psql (PostgreSQL) 18.6

CMD: PGPASSWORD=postgres psql -U postgres -h 127.0.0.1 -p 5433 -d amm_rag -tAc "select version()"
PostgreSQL 16.15 on x86_64-pc-linux-musl, compiled by gcc (Alpine 15.2.0) 15.2.0, 64-bit
```

(Server 16.15 runs in the `amm-rag-final-v4-postgres-1` Docker container, host port 5433.)

## Qdrant

```
CMD: curl -s http://localhost:6333/
{"title":"qdrant - vector search engine","version":"1.11.3","commit":"9fa86106e85d734765efe2c686a3ce72e553fb38"}
(commit hash as returned live)

CMD: curl -s http://localhost:6333/healthz
healthz check passed
```

## Tesseract OCR

```
CMD: tesseract --version   (first two lines)
tesseract v5.4.0.20240606
 leptonica-1.84.1
```

## Ollama

```
CMD: ollama --version
ollama version is 0.40.6

CMD: curl -s http://localhost:11434/api/tags | python -c "import sys,json;print([m['name'] for m in json.load(sys.stdin)['models']])"
['qwen2.5:3b', 'llama3.1:latest']
```

The Ollama server **is running** on this machine and has `llama3.1` pulled.
(An earlier collection at 17:40 recorded "server NOT running" — that was true
at that moment; the server answers now. Both records are kept for honesty;
the earlier file is in `../_quarantine/01a_env_1740_superseded.md`.)

## Active providers (secrets redacted)

From `backend/.env` (full redacted dump: `01c_env_file_redacted.txt`):

| Setting | Value | Real or offline stand-in |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | **Real** (llama3.1 via local Ollama) |
| `LLM_BASE_URL` | `http://localhost:11434` | — |
| `LLM_MODEL` | `llama3.1` | **Real** |
| `EMBEDDING_PROVIDER` | `sentence_transformers` | **Real** (BAAI/bge-small-en-v1.5, 384-dim) |
| `DATABASE_URL` | `postgresql+psycopg2://postgres:***@127.0.0.1:5433/amm_rag` | — |
| `QDRANT_URL` | `http://localhost:6333` | — |
| `JWT_SECRET` | `<REDACTED>` | secret — never printed |

Test-suite overrides (not the running server): `tests/conftest.py` forces
`EMBEDDING_PROVIDER=local_hash` + `LLM_PROVIDER=template` (offline stand-ins)
and database `amm_rag_test`.

## API health (live server started for this evidence run)

```
CMD: curl -s http://127.0.0.1:8000/api/health
{"status":"ok","app":"Adaptive Multi-Agent Multimodal RAG Platform","env":"development"}

CMD: curl -s http://127.0.0.1:8000/
{"message":"Adaptive Multi-Agent Multimodal RAG Platform is running. See /docs for the API."}
```

Server started by the takeover agent with:
`cd backend && .venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
(log: `backend/.devserver.log`, gitignored).

## Containers

```
CMD: docker ps --format "{{.Names}} | {{.Status}} | {{.Ports}}"
amm-rag-final-v4-postgres-1 | Up (healthy) | 0.0.0.0:5433->5432/tcp
amm-rag-final-v4-redis-1    | Up           | 0.0.0.0:6379->6379/tcp
amm-rag-final-v4-qdrant-1   | Up           | 0.0.0.0:6333-6334->6333-6334/tcp
```
