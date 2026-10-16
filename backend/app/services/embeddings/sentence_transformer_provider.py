"""
sentence-transformers embedding provider — the spec-mandated default
(section 3: "Use sentence-transformers. Default embedding model:
BAAI/bge-small-en-v1.5. The embedding model must be configurable.").

The model is downloaded from Hugging Face Hub on first use and cached
locally (`~/.cache/huggingface`) — this requires outbound network access
the first time a given model is used, or the model already present in
that cache (e.g. baked into a Docker image, or a mounted volume). If
neither is available, `embed()` raises `EmbeddingModelUnavailableError`
with a clear, actionable message instead of letting a raw
huggingface_hub/urllib3 traceback propagate.
"""
from functools import lru_cache

from app.core.config import get_settings
from app.services.embeddings.base import EmbeddingProvider, EmbeddingProviderError

settings = get_settings()


class EmbeddingModelUnavailableError(EmbeddingProviderError):
    def __init__(self, model_name: str, cause: Exception):
        self.model_name = model_name
        self.cause = cause
        super().__init__(
            f"Could not load embedding model '{model_name}'. This usually "
            "means it isn't cached locally and there's no network access "
            "to download it from Hugging Face Hub. Either allow outbound "
            "access to huggingface.co, pre-download the model into "
            "~/.cache/huggingface, or set EMBEDDING_PROVIDER=local_hash "
            f"for offline use. Underlying error: {cause}"
        )


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._model = None  # lazy — don't touch the network at import time

    def _get_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
            except Exception as exc:  # noqa: BLE001 — network/HF errors vary
                raise EmbeddingModelUnavailableError(self.model_name, exc) from exc
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        model = self._get_model()
        vectors = model.encode(texts, normalize_embeddings=True)
        return vectors.tolist()

    def dimension(self) -> int:
        return self._get_model().get_sentence_embedding_dimension()

    def name(self) -> str:
        return f"sentence_transformers:{self.model_name}"


@lru_cache
def get_cached_sentence_transformer_provider() -> SentenceTransformerEmbeddingProvider:
    return SentenceTransformerEmbeddingProvider()
