from app.core.config import get_settings
from app.services.llm.base import LLMProvider, LLMProviderError
from app.services.llm.gemini_provider import GeminiProvider
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.services.llm.template_provider import TemplateLLMProvider

settings = get_settings()


class UnknownLLMProviderError(LLMProviderError):
    """A misconfigured LLM_PROVIDER is a provider-layer failure like any
    other — subclassing LLMProviderError means callers that already
    handle that (response generation, the Phase 7 baseline) degrade
    gracefully here too, instead of this becoming an unhandled 500."""


def get_llm_provider() -> LLMProvider:
    provider = settings.LLM_PROVIDER
    if provider == "ollama":
        return OllamaProvider()
    if provider == "openai_compatible":
        return OpenAICompatibleProvider()
    if provider == "gemini":
        return GeminiProvider()
    if provider == "template":
        return TemplateLLMProvider()
    raise UnknownLLMProviderError(
        f"Unknown LLM_PROVIDER '{provider}'. Expected 'ollama', "
        "'openai_compatible', 'gemini', or 'template'."
    )
