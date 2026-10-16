from app.core.config import get_settings
from app.services.embeddings.base import EmbeddingProvider, EmbeddingProviderError
from app.services.embeddings.local_hash_provider import LocalHashEmbeddingProvider
from app.services.embeddings.sentence_transformer_provider import (
    get_cached_sentence_transformer_provider,
)

settings = get_settings()


class UnknownEmbeddingProviderError(EmbeddingProviderError):
    """A misconfigured EMBEDDING_PROVIDER is an embedding-layer failure
    like any other — subclassing EmbeddingProviderError means every
    caller that already handles that (the retrieval agent, /api/search)
    degrades gracefully here too, instead of this becoming an unhandled
    500."""


def get_embedding_provider() -> EmbeddingProvider:
    provider = settings.EMBEDDING_PROVIDER
    if provider == "sentence_transformers":
        return get_cached_sentence_transformer_provider()
    if provider == "local_hash":
        return LocalHashEmbeddingProvider(dimension=settings.EMBEDDING_DIMENSION)
    raise UnknownEmbeddingProviderError(
        f"Unknown EMBEDDING_PROVIDER '{provider}'. Expected "
        "'sentence_transformers' or 'local_hash'."
    )
