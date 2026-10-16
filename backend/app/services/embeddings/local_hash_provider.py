"""
Local, offline embedding fallback.

This is the classical "hashing trick" bag-of-words technique (the same
idea behind scikit-learn's HashingVectorizer / Vowpal Wabbit) — every
token is hashed into a fixed-size vector and counted, then L2-normalized.
It is a real, well-established representation, but it is NOT a semantic
embedding: it captures vocabulary overlap, not meaning. "dog" and
"puppy" will look unrelated to it, unlike a real sentence-transformers
model.

It exists for exactly one reason: this project's dev/test sandbox has no
outbound network access to huggingface.co (verified — requests return
HTTP 403 from the network egress proxy), so the spec-mandated
sentence-transformers model cannot be downloaded here. Rather than fake
a semantic result or silently skip embedding-dependent tests, this
provider makes the full chunking -> embedding -> storage pipeline
genuinely runnable end-to-end in this environment, clearly labeled the
whole way — `DocumentChunk.embedding_model` records
"local_hash:<dim>" so it's never confused with a real semantic
embedding in the data itself.

Set EMBEDDING_PROVIDER=sentence_transformers (the default) for any
environment with network access or a pre-cached model.
"""
import hashlib
import math
import re

from app.services.embeddings.base import EmbeddingProvider

_TOKEN_RE = re.compile(r"\w+")


class LocalHashEmbeddingProvider(EmbeddingProvider):
    def __init__(self, dimension: int = 384):
        self._dimension = dimension

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self._dimension
        for token in _TOKEN_RE.findall(text.lower()):
            index = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % self._dimension
            vector[index] += 1.0

        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def dimension(self) -> int:
        return self._dimension

    def name(self) -> str:
        return f"local_hash:{self._dimension}"
