"""Database engine, session factory, and declarative base configuration."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Provide a scoped SQLAlchemy database session per request.

    Yields:
        Session: Active database session bound to the configured engine.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        # Prevent connection leaks if a request handler raises an exception.
        db.close()
        