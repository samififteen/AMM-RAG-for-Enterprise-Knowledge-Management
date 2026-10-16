"""
Google Gemini provider (spec section 3: "Also make the architecture
compatible with: ... Google Gemini").

Uses the Generative Language API's REST interface directly
(`generateContent`) rather than the `google-generativeai` SDK, keeping
this project's dependency footprint the same shape across all three
providers (httpx + a thin wrapper, no provider-specific SDKs).
"""
import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMProvider, LLMProviderError

settings = get_settings()

_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class GeminiUnavailableError(LLMProviderError):
    def __init__(self, model: str, cause: Exception):
        super().__init__(
            f"Could not reach the Gemini API for model '{model}'. Check "
            "LLM_API_KEY, or set LLM_PROVIDER to another configured "
            f"provider. Underlying error: {cause}"
        )


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.LLM_API_KEY
        self.model = model or settings.LLM_MODEL

    def _generate_content(self, prompt: str, system: str | None, generation_config: dict) -> dict:
        payload: dict = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": generation_config}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        try:
            with httpx.Client(timeout=120.0) as client:
                response = client.post(
                    f"{_API_BASE}/models/{self.model}:generateContent",
                    params={"key": self.api_key},
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, OSError) as exc:
            raise GeminiUnavailableError(self.model, exc) from exc

    def generate(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
    ) -> str:
        data = self._generate_content(
            prompt, system, {"temperature": temperature, "maxOutputTokens": max_tokens}
        )
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def generate_structured(self, prompt: str, system: str | None = None) -> dict:
        import json

        data = self._generate_content(
            prompt, system, {"temperature": 0.0, "responseMimeType": "application/json"}
        )
        raw = data["candidates"][0]["content"]["parts"][0]["text"]
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMProviderError(f"Gemini JSON mode returned invalid JSON: {raw[:200]!r}") from exc

    def name(self) -> str:
        return f"gemini:{self.model}"
