from app.services.llm.gemini_provider import GeminiProvider, GeminiUnavailableError
from app.services.llm.ollama_provider import OllamaProvider, OllamaUnavailableError
from app.services.llm.openai_compatible_provider import (
    OpenAICompatibleProvider,
    OpenAICompatibleUnavailableError,
)
from app.services.llm.template_provider import TemplateLLMProvider


def test_template_provider_extracts_context_from_prompt():
    provider = TemplateLLMProvider()
    prompt = (
        "Context:\n[1] policy.pdf — Page 1\nEmployees get 20 days of annual leave.\n\n"
        "Question: How many days of leave do employees get?\n\nAnswer:"
    )
    result = provider.generate(prompt)
    assert "template provider" in result.lower()
    assert "20 days of annual leave" in result


def test_template_provider_handles_missing_context_gracefully():
    provider = TemplateLLMProvider()
    prompt = "Context:\n(no relevant documents were found)\n\nQuestion: anything?\n\nAnswer:"
    result = provider.generate(prompt)
    assert "no context" in result.lower()


def test_template_provider_generate_structured_returns_labeled_placeholder():
    provider = TemplateLLMProvider()
    result = provider.generate_structured("some prompt")
    assert "_template_provider_notice" in result


def test_template_provider_does_not_implement_embeddings():
    provider = TemplateLLMProvider()
    try:
        provider.embed(["text"])
        assert False, "expected NotImplementedError"
    except NotImplementedError:
        pass


def test_template_provider_name_identifies_itself():
    assert TemplateLLMProvider().name() == "template"


def test_ollama_provider_fails_cleanly_when_unreachable():
    """
    This sandbox has no Ollama server running (no local model host).
    Written to also pass in a normal dev environment with `ollama serve`
    running and the configured model pulled: if the call succeeds there,
    this confirms the real provider returns a plausible string instead.
    """
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.1")
    try:
        result = provider.generate("Say hello in one word.")
    except OllamaUnavailableError as exc:
        assert "ollama serve" in str(exc)
        assert "llama3.1" in str(exc)
    else:
        assert isinstance(result, str) and len(result) > 0


def test_openai_compatible_provider_fails_cleanly_when_unreachable():
    provider = OpenAICompatibleProvider(base_url="http://localhost:1/does-not-exist", model="gpt-4o-mini")
    try:
        provider.generate("Say hello in one word.")
        assert False, "expected OpenAICompatibleUnavailableError against an unreachable endpoint"
    except OpenAICompatibleUnavailableError as exc:
        assert "gpt-4o-mini" in str(exc)


def test_gemini_provider_fails_cleanly_without_credentials():
    provider = GeminiProvider(api_key="invalid-test-key", model="gemini-1.5-flash")
    try:
        provider.generate("Say hello in one word.")
        assert False, "expected GeminiUnavailableError with an invalid key"
    except GeminiUnavailableError as exc:
        assert "gemini-1.5-flash" in str(exc)
