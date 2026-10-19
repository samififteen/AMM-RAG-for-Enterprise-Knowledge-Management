"""
Application configuration.

Every external dependency (database, vector store, cache, LLM provider) is
controlled through environment variables so that no component is hard-coded
to one implementation. This is what lets Phase 5+ swap LLM providers or
vector stores without touching business logic.

Loaded once as a cached singleton via `get_settings()`.
"""
from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App metadata -----------------------------------------------------
    APP_NAME: str = "Adaptive Multi-Agent Multimodal RAG Platform"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api"
    DEBUG: bool = True

    # --- CORS ---------------------------------------------------------------
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # --- Relational database (PostgreSQL) -----------------------------------
    DATABASE_URL: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/amm_rag"
    )

    # --- Vector database (Qdrant) --------------------------------------------
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION: str = "enterprise_knowledge"

    # --- Cache / task queue (Redis) -------------------------------------------
    REDIS_URL: str = "redis://localhost:6379/0"

    # --- LLM provider abstraction ---------------------------------------------
    # LLM_PROVIDER selects the concrete implementation behind the LLMProvider
    # interface (app/services/llm). Supported now: "ollama". Planned:
    # "openai_compatible", "gemini".
    LLM_PROVIDER: str = "ollama"
    LLM_BASE_URL: str = "http://localhost:11434"
    LLM_API_KEY: str | None = None
    LLM_MODEL: str = "llama3.1"

    # --- Embeddings -------------------------------------------------------
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DIMENSION: int = 384
    # "sentence_transformers" is the spec-mandated default. "local_hash" is
    # a deterministic, no-internet-required fallback (see
    # app/services/embeddings/local_hash_provider.py) — used only where
    # explicitly configured (e.g. this sandbox's test suite, which has no
    # network access to huggingface.co to download model weights).
    EMBEDDING_PROVIDER: str = "sentence_transformers"

    # --- Chunking (spec section 5) -----------------------------------------
    # Extraction (Phase 4) already splits at natural structural boundaries
    # (page/paragraph/slide/sheet). These bound how much further an
    # individual boundary is split for retrieval-sized chunks.
    CHUNK_MAX_CHARS: int = 1000
    CHUNK_OVERLAP_CHARS: int = 150

    # --- Auth ---------------------------------------------------------------
    JWT_SECRET: str = "change-me-in-env"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24

    # --- Ingestion ------------------------------------------------------------
    OCR_ENABLED: bool = True
    MAX_UPLOAD_SIZE_MB: int = 50
    ALLOWED_UPLOAD_EXTENSIONS: List[str] = [
        ".pdf", ".docx", ".pptx", ".xlsx", ".txt", ".md",
        ".png", ".jpg", ".jpeg",
    ]
    STORAGE_DIR: str = "./storage/documents"

    # --- Confidence formula weights (Section 8 of the spec) -------------------
    CONFIDENCE_WEIGHT_RETRIEVAL: float = 0.35
    CONFIDENCE_WEIGHT_AGREEMENT: float = 0.25
    CONFIDENCE_WEIGHT_SOURCE_QUALITY: float = 0.20
    CONFIDENCE_WEIGHT_COVERAGE: float = 0.20
    CONFIDENCE_HIGH_THRESHOLD: float = 0.85
    CONFIDENCE_MEDIUM_THRESHOLD: float = 0.65


@lru_cache
def get_settings() -> Settings:
    return Settings()
