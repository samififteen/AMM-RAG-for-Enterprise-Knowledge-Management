"""
Template-based offline "LLM" provider.

THIS IS NOT A LANGUAGE MODEL. It does not understand the prompt, does
not reason, and does not generate novel text — it deterministically
extracts and lightly reformats the "Context:" block already present in
a RAG prompt (see app/services/rag/baseline.py and
app/agents/response_generation.py, which share the same prompt shape)
into a templated response, and returns a fixed placeholder JSON object
for `generate_structured`. If the prompt includes a
"CONTRADICTIONS DETECTED:" section (app/agents/contradiction_detection.py),
it echoes that back rather than the usual excerpt — enough to prove the
contradiction-disclosure mechanism reaches the final answer end to end,
without needing real reasoning to do it.

It exists for exactly one reason, mirroring
app/services/embeddings/local_hash_provider.py: this sandbox cannot
reach Ollama, OpenAI, or Gemini (no local model server, no internet
access to a paid API, no credentials) — see the Phase 7 README notes.
Using this instead of skipping RAG pipeline tests entirely means the
retrieval -> prompt construction -> citation formatting -> response
plumbing is still genuinely exercised end-to-end.

Any environment with a real provider configured and reachable
(LLM_PROVIDER=ollama being the spec default) should never use this.
`Message.pipeline` and QueryLog records what actually produced an
answer, so template-generated answers are never confused with real
model output in stored data.
"""
import re

from app.services.llm.base import LLMProvider


class TemplateLLMProvider(LLMProvider):
    def generate(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 512,
        temperature: float = 0.2,
    ) -> str:
        contradiction_match = re.search(
            r"CONTRADICTIONS DETECTED:\n(.*?)\nYou MUST", prompt, re.DOTALL
        )
        if contradiction_match:
            contradiction_text = contradiction_match.group(1).strip()
            return (
                "[template provider — not a real language model] "
                f"Note: the sources conflict on this point — {contradiction_text}"
            )

        match = re.search(r"Context:\n(.*?)\n\nQuestion:", prompt, re.DOTALL)
        context = match.group(1).strip() if match else ""
        first_source = context.split("\n\n")[0].strip() if context else ""

        if not first_source or first_source == "(no relevant documents were found)":
            return (
                "[template provider — not a real language model] "
                "No context was available to answer from."
            )

        excerpt = first_source[:280]
        return (
            "[template provider — not a real language model] "
            f"Based on the retrieved context, the most relevant excerpt is: \"{excerpt}\""
        )

    def generate_structured(self, prompt: str, system: str | None = None) -> dict:
        return {
            "_template_provider_notice": "not a real language model — deterministic placeholder",
            "summary": "structured output placeholder",
        }

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError(
            "TemplateLLMProvider does not implement embeddings — use "
            "app.services.embeddings instead."
        )

    def name(self) -> str:
        return "template"
