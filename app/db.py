import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Read the private VM-side .env when present. Environment variables still take
# precedence, which is useful for service managers and shell configuration.
load_dotenv()


class Base(DeclarativeBase):
    """Base class for SQLAlchemy database models."""


def database_url() -> URL:
    """Build a safely escaped PostgreSQL URL from private environment values."""
    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing database settings: " + ", ".join(missing)
            + ". Configure them in the VM's private .env file."
        )

    try:
        port = int(os.environ["DB_PORT"])
    except ValueError as exc:
        raise RuntimeError("DB_PORT must be the published PostgreSQL port number") from exc

    return URL.create(
        drivername="postgresql+psycopg2",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=port,
        database=os.environ["DB_NAME"],
    )


engine = create_engine(database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
