import uuid
from datetime import datetime, timezone

from app.models.document import Document, DocumentChunk
from app.models.user import Role, User
from app.retrieval.vector_store import get_vector_store


def _make_chunk(document_id, content, embedding, allowed_roles=None):
    return DocumentChunk(
        id=uuid.uuid4(),
        document_id=document_id,
        content=content,
        modality="text",
        embedding=embedding,
        allowed_roles=allowed_roles or [],
        created_at=datetime.now(timezone.utc),
    )


def _make_user(role_name="EMPLOYEE"):
    role = Role(id=uuid.uuid4(), name=role_name)
    user = User(
        id=uuid.uuid4(), email=f"{uuid.uuid4()}@example.com", hashed_password="x",
        full_name="Test", role_id=role.id,
    )
    user.role = role
    return user


def test_ensure_collection_is_idempotent():
    store = get_vector_store()
    store.ensure_collection(384)
    store.ensure_collection(384)  # must not raise on the second call


def test_upsert_and_search_returns_the_right_point():
    store = get_vector_store()
    store.ensure_collection(384)

    owner = _make_user()
    doc = Document(id=uuid.uuid4(), file_name="findme.pdf", owner_id=owner.id,
                    storage_path="/tmp/x", file_type="pdf")
    vector = [1.0] + [0.0] * 383
    chunk = _make_chunk(doc.id, "unique searchable content", vector)

    store.upsert_chunks([chunk], doc)
    results = store.search(vector, owner, limit=1)

    assert len(results) == 1
    assert results[0].payload["chunk_id"] == str(chunk.id)
    assert results[0].payload["file_name"] == "findme.pdf"
    assert results[0].payload["content"] == "unique searchable content"


def test_chunks_without_embeddings_are_never_upserted():
    store = get_vector_store()
    store.ensure_collection(384)

    owner = _make_user()
    doc = Document(id=uuid.uuid4(), file_name="no_embedding.pdf", owner_id=owner.id,
                    storage_path="/tmp/x", file_type="pdf")
    chunk_with = _make_chunk(doc.id, "has embedding", [0.5] * 384)
    chunk_without = _make_chunk(doc.id, "no embedding", None)

    # must not raise even though one chunk has no vector
    store.upsert_chunks([chunk_with, chunk_without], doc)

    results = store.search([0.5] * 384, owner, limit=10)
    chunk_ids = {r.payload["chunk_id"] for r in results}
    assert str(chunk_with.id) in chunk_ids
    assert str(chunk_without.id) not in chunk_ids


def test_delete_by_document_removes_its_points_only():
    store = get_vector_store()
    store.ensure_collection(384)

    owner = _make_user()
    doc_a = Document(id=uuid.uuid4(), file_name="a.pdf", owner_id=owner.id,
                      storage_path="/tmp/a", file_type="pdf")
    doc_b = Document(id=uuid.uuid4(), file_name="b.pdf", owner_id=owner.id,
                      storage_path="/tmp/b", file_type="pdf")
    vector = [0.7] * 384
    chunk_a = _make_chunk(doc_a.id, "doc a content", vector)
    chunk_b = _make_chunk(doc_b.id, "doc b content", vector)

    store.upsert_chunks([chunk_a], doc_a)
    store.upsert_chunks([chunk_b], doc_b)

    store.delete_by_document(doc_a.id)

    results = store.search(vector, owner, limit=10)
    chunk_ids = {r.payload["chunk_id"] for r in results}
    assert str(chunk_a.id) not in chunk_ids
    assert str(chunk_b.id) in chunk_ids


def test_authorization_filter_enforced_at_query_time_not_after():
    """
    The critical spec requirement (section 3): "Do NOT retrieve
    unauthorized documents and filter them afterward. Authorization
    filtering must happen during retrieval whenever possible."

    Design: user A's chunk is a near-perfect vector match for the query;
    user B's own chunk is a weak match. If authorization were a
    post-filter applied to Qdrant's already-returned top-1 globally, B's
    search would return EMPTY (the top-1 result — A's chunk — gets
    discarded afterward, and nothing replaces it). If authorization is a
    real query-time filter, Qdrant only ever considers B's own points,
    so B's search correctly returns B's own (weaker) chunk instead.
    """
    store = get_vector_store()
    store.ensure_collection(384)

    user_a = _make_user()
    user_b = _make_user()

    doc_a = Document(id=uuid.uuid4(), file_name="a_confidential.pdf", owner_id=user_a.id,
                      storage_path="/tmp/a", file_type="pdf")
    doc_b = Document(id=uuid.uuid4(), file_name="b_own.pdf", owner_id=user_b.id,
                      storage_path="/tmp/b", file_type="pdf")

    query_vector = [1.0] + [0.0] * 383
    near_perfect_match = [0.999] + [0.001] * 383  # belongs to A
    weak_match = [0.1] + [0.0] * 382 + [0.995]     # belongs to B

    chunk_a = _make_chunk(doc_a.id, "A's highly relevant content", near_perfect_match)
    chunk_b = _make_chunk(doc_b.id, "B's only marginally relevant content", weak_match)

    store.upsert_chunks([chunk_a], doc_a)
    store.upsert_chunks([chunk_b], doc_b)

    results = store.search(query_vector, user_b, limit=1)

    assert len(results) == 1, "query-time filtering should still return B's own best match"
    assert results[0].payload["chunk_id"] == str(chunk_b.id)
    assert results[0].payload["owner_id"] == str(user_b.id)


def test_elevated_role_sees_everyone_documents():
    store = get_vector_store()
    store.ensure_collection(384)

    owner = _make_user("EMPLOYEE")
    admin = _make_user("ADMIN")

    doc = Document(id=uuid.uuid4(), file_name="employee_doc.pdf", owner_id=owner.id,
                    storage_path="/tmp/x", file_type="pdf")
    vector = [0.3] * 384
    chunk = _make_chunk(doc.id, "employee content", vector)
    store.upsert_chunks([chunk], doc)

    results = store.search(vector, admin, limit=10)
    chunk_ids = {r.payload["chunk_id"] for r in results}
    assert str(chunk.id) in chunk_ids


def test_allowed_roles_grant_visibility_beyond_ownership():
    store = get_vector_store()
    store.ensure_collection(384)

    owner = _make_user("EMPLOYEE")
    hr_user = _make_user("HR")

    doc = Document(id=uuid.uuid4(), file_name="hr_visible.pdf", owner_id=owner.id,
                   storage_path="/tmp/x", file_type="pdf")
    vector = [0.2] * 384
    # this chunk isn't owned by hr_user, but is explicitly granted to the
    # HR role — the schema-ready mechanism Phase 12 will populate for real
    chunk = _make_chunk(doc.id, "hr-granted content", vector, allowed_roles=["HR"])
    store.upsert_chunks([chunk], doc)

    results = store.search(vector, hr_user, limit=10)
    chunk_ids = {r.payload["chunk_id"] for r in results}
    assert str(chunk.id) in chunk_ids

    stranger = _make_user("FINANCE")
    stranger_results = store.search(vector, stranger, limit=10)
    stranger_chunk_ids = {r.payload["chunk_id"] for r in stranger_results}
    assert str(chunk.id) not in stranger_chunk_ids
