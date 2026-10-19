"""
Shared pytest fixtures.

Tests run against a real Postgres database (`amm_rag_test`), not sqlite or
a mock session — SQLAlchemy dialect differences (UUID, ARRAY, JSONB used
in the models) don't exist on sqlite, and the point of these tests is to
prove the actual auth flow works against the actual schema.
"""
import shutil
import tempfile
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.database import session as db_session_module
from app.database.session import Base, get_db
from app.main import app
from app.models.enums import RoleName
from app.models.user import Role

# Derive the test URL from the app's own DATABASE_URL so host, port and
# credentials always track the running setup. This project's docker-compose
# maps Postgres to 5433 (not the documented 5432 default), and a system-wide
# postgres.exe can occupy 5432 with different credentials — hardcoding the
# default made every test die on auth instead of testing anything.
#
# Keep this as a URL *object*: `str(URL)` renders with the password masked
# (literally `***`), so stringifying before create_engine authenticates with
# a fake password. create_engine accepts URL instances directly.
TEST_DATABASE_URL = make_url(get_settings().DATABASE_URL).set(database="amm_rag_test")

engine = create_engine(TEST_DATABASE_URL, future=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


@pytest.fixture(scope="session", autouse=True)
def _test_storage_dir():
    temp_dir = tempfile.mkdtemp(prefix="amm_rag_test_storage_")
    get_settings().STORAGE_DIR = temp_dir
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(scope="session", autouse=True)
def _use_offline_embedding_provider():
    """
    This sandbox has no outbound network access to huggingface.co (see
    app/services/embeddings/local_hash_provider.py for the verified
    403), so the spec-default `sentence_transformers` provider can't
    download BAAI/bge-small-en-v1.5 here. Tests run against the
    deterministic offline fallback instead — a real environment with
    network access should leave EMBEDDING_PROVIDER at its default.
    """
    settings = get_settings()
    original = settings.EMBEDDING_PROVIDER
    settings.EMBEDDING_PROVIDER = "local_hash"
    yield
    settings.EMBEDDING_PROVIDER = original


@pytest.fixture(scope="session", autouse=True)
def _use_offline_llm_provider():
    """
    This sandbox has no reachable Ollama server, no OpenAI/Gemini
    credentials, and no internet access to those APIs anyway — see
    app/services/llm/template_provider.py. Tests run against the
    deterministic, explicitly-non-AI template provider instead. Any
    environment with a real LLM configured and reachable
    (LLM_PROVIDER=ollama being the spec default) should never set this.
    """
    settings = get_settings()
    original = settings.LLM_PROVIDER
    settings.LLM_PROVIDER = "template"
    yield
    settings.LLM_PROVIDER = original


@pytest.fixture(scope="session", autouse=True)
def _use_test_qdrant_collection():
    """
    Runs against the same real Qdrant instance as dev, but in its own
    collection so the test suite never depends on or pollutes
    `enterprise_knowledge`. Cleared before and after the session since
    Qdrant (unlike the test Postgres database) isn't recreated per run.
    """
    from qdrant_client import QdrantClient

    settings = get_settings()
    original = settings.QDRANT_COLLECTION
    settings.QDRANT_COLLECTION = "enterprise_knowledge_test"

    client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)
    client.delete_collection(settings.QDRANT_COLLECTION)  # no-op if it doesn't exist

    yield

    client.delete_collection(settings.QDRANT_COLLECTION)
    settings.QDRANT_COLLECTION = original


@pytest.fixture(scope="session", autouse=True)
def _patch_background_session_factory():
    """
    The extraction background task (app/services/extraction_service.py)
    opens its own DB session rather than reusing the request's — correct
    for production, but it means it would otherwise connect to the real
    dev database instead of `amm_rag_test`. Point it at the test database
    for the duration of the test session.
    """
    original = db_session_module.SessionLocal
    db_session_module.SessionLocal = TestingSessionLocal
    yield
    db_session_module.SessionLocal = original


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        for role_name in RoleName:
            db.add(Role(id=uuid.uuid4(), name=role_name.value))
        db.commit()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def register_user(client):
    """Returns a function that registers a unique user and returns
    (auth_headers, user_json)."""

    def _register(email: str, password: str = "supersecret1", full_name: str = "Test User"):
        resp = client.post(
            "/api/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        headers = {"Authorization": f"Bearer {body['access_token']}"}
        return headers, body["user"]

    return _register
