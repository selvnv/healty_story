from datetime import UTC, datetime
from urllib.parse import urlsplit

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import hash_session_token, verify_csrf_token
from app.modules.auth.models import User, UserSession


def get_current_session(
    request: Request,
    db: Session = Depends(get_db),
) -> UserSession:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Требуется авторизация")

    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == hash_session_token(token),
            UserSession.expires_at > datetime.now(UTC),
        )
    )
    if session is None or not session.user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Сессия истекла или недействительна")
    return session


def get_current_user(session: UserSession = Depends(get_current_session)) -> User:
    return session.user


def require_csrf(
    request: Request,
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> None:
    csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
    origin = request.headers.get("origin")
    request_host = request.headers.get("host", "").casefold()
    origin_host = urlsplit(origin).netloc.casefold() if origin else None
    if origin_host and origin_host != request_host:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Недопустимый источник запроса")
    if (
        not csrf_cookie
        or not csrf_header
        or csrf_cookie != csrf_header
        or not verify_csrf_token(csrf_header)
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Проверка CSRF не пройдена")
