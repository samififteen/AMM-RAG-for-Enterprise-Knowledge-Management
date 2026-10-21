# Environment Evidence
Collected: 2026-10-20T17:40:25+05:30

## Python version
```
Python 3.12.1
```

## psql client version
```
psql (PostgreSQL) 18.6
```

## PostgreSQL server version (127.0.0.1:5433)
```
                                         version                                          
------------------------------------------------------------------------------------------
 PostgreSQL 16.15 on x86_64-pc-linux-musl, compiled by gcc (Alpine 15.2.0) 15.2.0, 64-bit
(1 row)

```

## Tesseract version
```
tesseract v5.4.0.20240606
 leptonica-1.84.1
  libgif 5.2.1 : libjpeg 8d (libjpeg-turbo 3.0.1) : libpng 1.6.43 : libtiff 4.6.0 : zlib 1.3 : libwebp 1.4.0 : libopenjp2 2.5.2
 Found AVX2
 Found AVX
 Found FMA
 Found SSE4.1
 Found libarchive 3.7.4 zlib/1.3.1 liblzma/5.6.1 bz2lib/1.0.8 liblz4/1.9.4 libzstd/1.5.6
```

## Ollama CLI version (server NOT running)
```
ollama version is 0.40.6
```

## Qdrant version (http://localhost:6333/)
```
HTTP 200
{"title":"qdrant - vector search engine","version":"1.11.3","commit":"9fa86106e85d734765efe2c686a3ce975e53fb38"}
```

## backend/.env (JWT_SECRET redacted)
```
# Local development configuration (derived from ../.env.example)

# --- Relational database ---
DATABASE_URL=postgresql+psycopg2://postgres:postgres@127.0.0.1:5433/amm_rag
# --- Vector database ---
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=

# --- Cache / task queue ---
REDIS_URL=redis://localhost:6379/0

# --- LLM provider ---
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434
LLM_API_KEY=
LLM_MODEL=llama3.1

# --- Embeddings ---
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
EMBEDDING_PROVIDER=sentence_transformers
CHUNK_MAX_CHARS=1000
CHUNK_OVERLAP_CHARS=150

# --- Auth ---
JWT_SECRET=<REDACTED>

# --- Ingestion ---
OCR_ENABLED=true
STORAGE_DIR=./storage/documents
```

## API Health Check
GET http://127.0.0.1:8000/api/health
HTTP 200
{"status":"ok","app":"Adaptive Multi-Agent Multimodal RAG Platform","env":"development"}

## API Root
GET http://127.0.0.1:8000/
HTTP 200
{"message":"Adaptive Multi-Agent Multimodal RAG Platform is running. See /docs for the API."}
