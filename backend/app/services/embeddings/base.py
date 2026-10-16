"""
Embedding provider interface.

Mirrors the spec's `LLMProvider` abstraction (section 3: "Never hard-code
one provider throughout the application") for the embedding side —
`app/services/embeddings/factory.py` picks the concrete implementation
from `settings.EMBEDDING_PROVIDER`, so nothing above this layer needs to
know or care which one is active.
"""
from abc import ABC, abstractmethod


class EmbeddingProviderError(Exception):
    """Base class for embedding-provider failures — callers can catch
    this without knowing which concrete provider is configured."""


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text, same order."""

    @abstractmethod
    def dimension(self) -> int:
        """The length of every vector this provider returns."""

    @abstractmethod
    def name(self) -> str:
        """Identifier recorded on DocumentChunk.embedding_model — lets a
        future re-embedding job find chunks embedded by a since-changed
        provider/model."""
