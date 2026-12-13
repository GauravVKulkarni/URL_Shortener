import secrets
import string
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from flask import current_app
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models.url import Url

# 62 URL-safe alphanumeric characters: 0-9, a-z, A-Z (62^6 = ~56.8 billion combinations)
BASE62_ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase
SHORT_CODE_LENGTH = 6
MAX_COLLISION_RETRIES = 5


# --- Domain Exceptions ---
class ShortenerError(Exception):
    """Base exception for URL shortener domain errors."""


class InvalidURLError(ShortenerError):
    """Raised when the supplied URL is malformed or uses an unsafe scheme."""


class ShortCodeGenerationError(ShortenerError):
    """Raised when a unique short code cannot be generated after max retries."""


class URLNotFoundOrExpiredError(ShortenerError):
    """Raised when a short code does not exist or has passed its expiration timestamp."""


# --- Core Service Functions ---
def generate_base62_code(length: int = SHORT_CODE_LENGTH) -> str:
    """Generate a cryptographically random Base62 string of fixed length."""
    # `secrets.choice` uses OS-level entropy (/dev/urandom), preventing attackers
    # from predicting sequential short codes (unlike the `random` module).
    return "".join(secrets.choice(BASE62_ALPHABET) for _ in range(length))


def validate_url(raw_url: str) -> str:
    """Validate URL structure and restrict schemes to http/https to prevent open-redirect XSS."""
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise InvalidURLError("URL must be a non-empty string.")

    cleaned_url = raw_url.strip()
    parsed = urlparse(cleaned_url)

    # Block dangerous schemes like `javascript:...` or `file://...` and ensure a host exists
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise InvalidURLError("URL must include a valid http:// or https:// scheme and domain.")

    return cleaned_url


def create_short_url(
    long_url: str,
    expires_in_hours: int | None = None,
    user_id: int | None = None,
) -> Url:
    """Validate input, generate a unique short code with collision retry, and persist to DB."""
    validated_url = validate_url(long_url)
    now_utc = datetime.now(timezone.utc)

    # Calculate expiration timestamp in UTC
    if expires_in_hours is not None:
        if not isinstance(expires_in_hours, int) or expires_in_hours <= 0:
            raise InvalidURLError("'expires_in_hours' must be a positive integer.")
        expires_at = now_utc + timedelta(hours=expires_in_hours)
    else:
        default_days = current_app.config.get("DEFAULT_EXPIRY_DAYS", 30)
        expires_at = now_utc + timedelta(days=default_days)

    # Optimistic Insert with Collision Retry:
    # Instead of running a separate SELECT query first (which suffers from TOCTOU race
    # conditions under concurrent traffic), we insert directly and let PostgreSQL's
    # PRIMARY KEY constraint enforce uniqueness atomically.
    for _ in range(MAX_COLLISION_RETRIES):
        candidate_code = generate_base62_code()
        new_url = Url(
            short_code=candidate_code,
            long_url=validated_url,
            created_at=now_utc,
            expires_at=expires_at,
            user_id=user_id,
        )
        try:
            db.session.add(new_url)
            db.session.commit()
            return new_url
        except IntegrityError:
            # Primary key collision occurred; roll back the failed transaction and retry
            db.session.rollback()

    raise ShortCodeGenerationError(
        f"Could not generate a unique short code after {MAX_COLLISION_RETRIES} attempts."
    )


def resolve_short_url(short_code: str) -> str:
    """Look up a short code, enforce lazy expiration, and return its destination URL."""
    # `db.session.get()` performs a direct Primary Key lookup (and checks SQLAlchemy's
    # identity map first), which is faster and cleaner than `.filter_by(...).first()`.
    url_record = db.session.get(Url, short_code)

    if url_record is None:
        raise URLNotFoundOrExpiredError("Short URL not found.")

    # Lazy Expiration Check:
    # If the link has expired, delete it cleanly and report it as unavailable.
    now_utc = datetime.now(timezone.utc)
    if url_record.expires_at is not None and now_utc >= url_record.expires_at:
        db.session.delete(url_record)
        db.session.commit()
        raise URLNotFoundOrExpiredError("Short URL has expired.")

    return url_record.long_url
