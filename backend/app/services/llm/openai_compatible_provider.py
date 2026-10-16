"""
OpenAI-compatible provider (spec section 3: "Also make the architecture
compatible with: OpenAI-compatible APIs ... other OpenAI-compatible LLM
endpoints"). Works against the OpenAI API itself, or any endpoint that
speaks the same `/v1/chat/completions` and `/v1/embeddings` shape
(vLLM, LM Studio, Together AI, etc.) — only `LLM_BASE_URL` changes.
"""
import json

import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMProvider, LLMProviderError

settings = get_settings()


class OpenAICompatibleUnavailableError(LLMProviderError):
    def __init__(self, base_url: str, model: str, cause: Exception):
        super().__init__(
            f"Could not reach the OpenAI-compatible endpoint at {base_url} "
            f"for model '{model}'. Check LLM_BASE_URL and LLM_API_KEY, or "
            f"set LLM_PROVIDER to another configured provider. Underlying "
            f"error: {cause}"
        )


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None):
        self.base_url = (base_url or settings.LLM_BASE_URL).rstrip("/")
        self.api_key = api_key or settings.LLM_API_KEY
        self.model = model or settings.LLM_MODEL

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _chat(self, messages: list[dict], extra: dict | None = None) -> dict:
        payload = {"model": self.model, "messages": messages, **(extra or {})}
        try:
            with httpx.Client(timeout=120.0) as client:
                response = client.post(
                    f"{self.base_url}/v1/chat/completions", json=payload, headers=self._headers()
                )
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, OSError) as exc:
            raise OpenAICompatibleUnavailableError(self.base_url, self.model, exc) from exc

    def generate(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
    ) -> str:
        messages = ([{"role": "system", "content": system}] if system else []) + [
            {"role": "user", "content": prompt}
        ]
        data = self._chat(messages, {"max_tokens": max_tokens, "temperature": temperature})
        return data["choices"][0]["message"]["content"]

    def generate_structured(self, prompt: str, system: str | None = None) -> dict:
        messages = ([{"role": "system", "content": system}] if system else []) + [
            {"role": "user", "content": prompt}
        ]
        data = self._chat(messages, {"temperature": 0.0, "response_format": {"type": "json_object"}})
        raw = data["choices"][0]["message"]["content"]
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMProviderError(
                f"OpenAI-compatible JSON mode returned invalid JSON: {raw[:200]!r}"
            ) from exc

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            with httpx.Client(timeout=120.0) as client:
                response = client.post(
                    f"{self.base_url}/v1/embeddings",
                    json={"model": self.model, "input": texts},
                    headers=self._headers(),
                )
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, OSError) as exc:
            raise OpenAICompatibleUnavailableError(self.base_url, self.model, exc) from exc
        return [item["embedding"] for item in data["data"]]

    def name(self) -> str:
        return f"openai_compatible:{self.model}"
