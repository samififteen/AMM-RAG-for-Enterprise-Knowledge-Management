"""
Ollama provider — the spec-mandated default (section 3: "Primary
development option: Ollama, Llama 3.x or another locally available
instruct model").

Talks to Ollama's REST API directly (`/api/generate`, `/api/embeddings`)
over HTTP — no Ollama-specific SDK dependency, just httpx (already a
project dependency). Requires a running Ollama server
(`ollama serve`, default `http://localhost:11434`) with the configured
model already pulled (`ollama pull llama3.1`).
"""
import json

import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMProvider, LLMProviderError

settings = get_settings()


class OllamaUnavailableError(LLMProviderError):
    def __init__(self, base_url: str, model: str, cause: Exception):
        self.base_url = base_url
        self.model = model
        self.cause = cause
        super().__init__(
            f"Could not reach Ollama at {base_url} for model '{model}'. "
            "Make sure `ollama serve` is running and the model has been "
            f"pulled (`ollama pull {model}`), or set LLM_PROVIDER to "
            "another configured provider. Underlying error: "
            f"{cause}"
        )


class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = (base_url or settings.LLM_BASE_URL).rstrip("/")
        self.model = model or settings.LLM_MODEL

    def _post(self, path: str, payload: dict) -> dict:
        try:
            with httpx.Client(timeout=120.0) as client:
                response = client.post(f"{self.base_url}{path}", json=payload)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, OSError) as exc:
            raise OllamaUnavailableError(self.base_url, self.model, exc) from exc

    def generate(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
    ) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        data = self._post("/api/generate", payload)
        return data.get("response", "")

    def generate_structured(self, prompt: str, system: str | None = None) -> dict:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0},
        }
        data = self._post("/api/generate", payload)
        raw = data.get("response", "")
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMProviderError(
                f"Ollama's JSON mode returned invalid JSON: {raw[:200]!r}"
            ) from exc

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [
            self._post("/api/embeddings", {"model": self.model, "prompt": t})["embedding"]
            for t in texts
        ]

    def name(self) -> str:
        return f"ollama:{self.model}"
