import math

from app.services.embeddings.local_hash_provider import LocalHashEmbeddingProvider
from app.services.embeddings.sentence_transformer_provider import (
    EmbeddingModelUnavailableError,
    SentenceTransformerEmbeddingProvider,
)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def test_local_hash_provider_is_deterministic():
    provider = LocalHashEmbeddingProvider(dimension=128)
    v1 = provider.embed(["Employees get 20 days of annual leave."])[0]
    v2 = provider.embed(["Employees get 20 days of annual leave."])[0]
    assert v1 == v2


def test_local_hash_provider_dimension_matches_config():
    provider = LocalHashEmbeddingProvider(dimension=256)
    vectors = provider.embed(["some text"])
    assert len(vectors[0]) == 256
    assert provider.dimension() == 256


def test_local_hash_provider_vectors_are_unit_normalized():
    provider = LocalHashEmbeddingProvider(dimension=128)
    vector = provider.embed(["Revenue grew twelve percent this quarter."])[0]
    norm = math.sqrt(sum(v * v for v in vector))
    assert abs(norm - 1.0) < 1e-6


def test_local_hash_provider_shared_vocabulary_scores_higher_than_unrelated_text():
    provider = LocalHashEmbeddingProvider(dimension=384)
    a, b, c = provider.embed([
        "Employees are entitled to twenty days of annual leave per year.",
        "Annual leave entitlement for employees is twenty days per year.",
        "The kitchen recipe requires two cups of flour and one egg.",
    ])
    related_score = _cosine_similarity(a, b)
    unrelated_score = _cosine_similarity(a, c)
    assert related_score > unrelated_score


def test_local_hash_provider_name_identifies_itself():
    provider = LocalHashEmbeddingProvider(dimension=384)
    assert provider.name() == "local_hash:384"


def test_sentence_transformer_provider_handles_unavailable_model_cleanly():
    """
    This sandbox has no network access to huggingface.co (see
    local_hash_provider.py's docstring for the verified 403), so loading
    the real model is expected to fail here — the point of this test is
    that it fails *cleanly* with a documented error, not a raw traceback.

    Written to also pass in a normal environment with network access or
    a pre-cached model: if loading actually succeeds there, this
    confirms the real provider returns a correctly-shaped vector instead.
    """
    provider = SentenceTransformerEmbeddingProvider()
    try:
        vectors = provider.embed(["A short test sentence."])
    except EmbeddingModelUnavailableError as exc:
        assert "EMBEDDING_PROVIDER=local_hash" in str(exc)
        assert provider.model_name in str(exc)
    else:
        assert len(vectors) == 1
        assert len(vectors[0]) == provider.dimension()
