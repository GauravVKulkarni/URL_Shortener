import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve the project root dynamically (two levels up from app/config.py)
# so .env loads reliably regardless of which working directory you run the app from.
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")


class Config:
    """Centralized application configuration loaded from environment variables."""

    # SQLAlchemy connection string. The '+psycopg' dialect explicitly tells SQLAlchemy
    # to use the modern psycopg v3 driver rather than legacy psycopg2.
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://server:pass@127.0.0.1:5432/urlsdb",
    )

    # Disables SQLAlchemy's legacy event notification system, saving memory overhead.
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    # Connection pool tuning:
    # - pool_pre_ping: Sends a lightweight 'SELECT 1' before handing out a pooled
    #   connection, preventing stale connection crashes if the DB container restarts.
    SQLALCHEMY_ENGINE_OPTIONS: dict = {
        "pool_size": 5,
        "max_overflow": 10,
        "pool_pre_ping": True,
    }

    # Domain settings used by the service layer
    BASE_URL: str = os.getenv("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
    DEFAULT_EXPIRY_DAYS: int = int(os.getenv("DEFAULT_EXPIRY_DAYS", "30"))
