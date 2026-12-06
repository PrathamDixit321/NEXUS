"""Database engine and session helpers."""

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings


settings = get_settings()
database_url = make_url(settings.database_url)
if database_url.drivername.startswith("sqlite") and database_url.database and database_url.database != ":memory:":
    Path(database_url.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif database_url.drivername.startswith("postgresql+psycopg"):
    # Supabase Transaction Pooler is PgBouncer in transaction mode. psycopg's
    # automatic prepared statements are session-scoped and therefore unsafe
    # when PgBouncer can hand a later query to another database connection.
    connect_args = {"prepare_threshold": None}
else:
    connect_args = {}
engine = create_engine(settings.database_url, connect_args=connect_args)
# Keep request-scoped model attributes available after audit/session commits.
# API handlers frequently write an audit record after authenticating a user; the
# default SQLAlchemy expiration causes another database read for that same user
# and made the login flow fragile when a long-lived request was in progress.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for persistence models."""


def get_db():
    """Provide one database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
