"""
LLM provider interface (spec section 3):

    "Create an abstraction such as: LLMProvider with methods such as:
    generate(), generate_structured(), embed(). The actual provider
    should be controlled through environment variables."

`embed()` has a default that raises — it exists for spec fidelity (some
providers, e.g. OpenAI-compatible APIs, can serve both chat and
embeddings) but this project's actual embedding pipeline (Phase 5) uses
the dedicated `app.services.embeddings` abstraction backed by
sentence-transformers, not an LLM API. A provider only needs to override
`embed()` if something is deliberately routed through it instead.
"""
from abc import ABC, abstractmethod


class LLMProviderError(Exception):
    """Base class for LLM provider failures — callers can catch this
    without knowing which concrete provider is configured."""


class LLMProvider(ABC):
    @abstractmethod
    def generate(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
    ) -> str:
        """Free-text completion."""

    @abstractmethod
    def generate_structured(self, prompt: str, system: str | None = None) -> dict:
        """
        Returns a parsed JSON object. The prompt itself must describe the
        desired shape — most local/open models (Ollama's JSON mode
        included) constrain output to *valid JSON*, not a specific
        schema, so schema description is the caller's job, not this
        method's.
        """

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError(
            f"{self.name()} does not implement embeddings — use "
            "app.services.embeddings for this project's embedding pipeline."
        )

    @abstractmethod
    def name(self) -> str:
        """Identifier for logging/QueryLog — e.g. 'ollama:llama3.1'."""
