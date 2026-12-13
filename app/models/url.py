from datetime import datetime, timezone
from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.extensions import db


class Url(db.Model):
    """ORM model representing a shortened URL mapping in PostgreSQL."""

    __tablename__ = "urls"

    # 6-character Base62 string serves directly as the Primary Key.
    # PostgreSQL automatically builds a unique B-tree index on primary keys,
    # guaranteeing O(log N) lookups on every redirect.
    short_code: Mapped[str] = mapped_column(String(16), primary_key=True)

    # `Text` avoids arbitrary 255-character truncation on URLs with long query parameters.
    long_url: Mapped[str] = mapped_column(Text, nullable=False)

    # `DateTime(timezone=True)` maps to PostgreSQL's `TIMESTAMPTZ`, storing UTC accurately.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Nullable placeholder for future authentication integration (foreign key to `users.id` later)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    def __repr__(self) -> str:
        return f"<Url short_code={self.short_code!r} long_url={self.long_url[:30]!r}>"
