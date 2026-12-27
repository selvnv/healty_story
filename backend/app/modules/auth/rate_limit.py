"""Small, persistent fixed-window auth limiter, shared by all API workers."""
import hashlib
import hmac
import math
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import case, delete, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.auth.models import AuthRateLimit


def upsert(db: Session, model):
    # PostgreSQL is production; SQLite is used by the existing isolated tests.
    return (sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert)(model)


def rate_key(scope: str, email: str = "") -> str:
    return hmac.new(
        settings.secret_key.encode(), f"auth-rate:{scope}:{email.strip().lower()}".encode(), hashlib.sha256
    ).hexdigest()


def reserve(db: Session, scope: str, limit: int, window_seconds: int, email: str = "") -> None:
    """Atomically reserve a slot before any expensive password verification.

    The blocked window is never extended by additional requests. Commit the
    counter separately, so a failed authentication cannot roll it back.
    """
    now = datetime.now(UTC)
    expires = now + timedelta(seconds=window_seconds)
    key = rate_key(scope, email)
    table = AuthRateLimit.__table__
    expired = table.c.expires_at <= now
    stmt = upsert(db, AuthRateLimit).values(key=key, attempts=1, expires_at=expires)
    stmt = stmt.on_conflict_do_update(
        index_elements=[table.c.key],
        set_={
            "attempts": case((expired, 1), else_=table.c.attempts + 1),
            "expires_at": case((expired, expires), else_=table.c.expires_at),
        },
        where=or_(expired, table.c.attempts < limit),
    ).returning(table.c.attempts)
    result = db.execute(stmt).scalar_one_or_none()
    if result is None:
        blocked_until = db.scalar(select(AuthRateLimit.expires_at).where(AuthRateLimit.key == key))
        db.commit()
        if blocked_until is not None and blocked_until.tzinfo is None:
            blocked_until = blocked_until.replace(tzinfo=UTC)
        seconds = max(1, math.ceil((blocked_until - now).total_seconds())) if blocked_until else window_seconds
        minutes = math.ceil(seconds / 60)
        raise HTTPException(
            status_code=429,
            detail=f"Слишком много попыток. Попробуй снова через {minutes} мин.",
            headers={"Retry-After": str(seconds), "Cache-Control": "no-store"},
        )
    db.commit()


def limit_auth(db: Session, scope: str, email: str, *, limit: int = 5, window_seconds: int = 900) -> None:
    # Bound work and the number of distinct email buckets without trusting
    # client-supplied forwarding headers or needing proxy/IP configuration.
    reserve(db, f"{scope}-global", 60, 60)
    db.execute(delete(AuthRateLimit).where(AuthRateLimit.expires_at <= datetime.now(UTC)))
    db.commit()
    reserve(db, scope, limit, window_seconds, email)


def clear_rate(db: Session, scope: str, email: str) -> None:
    db.execute(delete(AuthRateLimit).where(AuthRateLimit.key == rate_key(scope, email)))
