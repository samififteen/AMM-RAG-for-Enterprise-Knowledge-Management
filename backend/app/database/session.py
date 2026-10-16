"""
SQLAlchemy engine and session factory.

Engine creation is lazy/pooled — importing this module does not open a
connection, so the app can boot even before Postgres is reachable (useful
for the Phase 1 smoke test and for `alembic` tooling in Phase 2).
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Declarative base every ORM model (Phase 2+) inherits from."""
    pass


def get_db() -> Session:
    """FastAPI dependency that yields a request-scoped DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
