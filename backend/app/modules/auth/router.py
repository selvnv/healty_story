from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_csrf_token
from app.modules.auth.dependencies import get_current_session, get_current_user, require_csrf
from app.modules.auth.models import User, UserSession
from app.modules.auth.schemas import AuthResponse, Credentials, RegistrationStatus, UserRead
from app.modules.auth.service import (
    authenticate_user,
    create_user,
    create_user_session,
    registration_is_available,
)

router = APIRouter(tags=["auth"])


def prevent_cache(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


def set_auth_cookies(response: Response, raw_session_token: str, csrf_token: str) -> None:
    common = {
        "secure": settings.secure_cookies,
        "samesite": "lax",
        "path": "/",
    }
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_session_token,
        max_age=settings.session_ttl_hours * 60 * 60,
        httponly=True,
        **common,
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        max_age=settings.session_ttl_hours * 60 * 60,
        httponly=False,
        **common,
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(settings.session_cookie_name, path="/", secure=settings.secure_cookies, samesite="lax")
    response.delete_cookie(settings.csrf_cookie_name, path="/", secure=settings.secure_cookies, samesite="lax")


@router.get("/csrf", summary="Get CSRF token")
def get_csrf_token(response: Response) -> dict[str, str]:
    prevent_cache(response)
    token = create_csrf_token()
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 60 * 60,
        httponly=False,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )
    return {"csrf_token": token}


@router.get("/registration-status", response_model=RegistrationStatus)
def get_registration_status(
    response: Response, db: Session = Depends(get_db)
) -> RegistrationStatus:
    prevent_cache(response)
    return RegistrationStatus(registration_available=registration_is_available(db))


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
)
def register(
    payload: Credentials,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    prevent_cache(response)
    if not registration_is_available(db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Регистрация новых аккаунтов отключена")

    existing_user = db.scalar(select(User).where(User.email == payload.email))
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Аккаунт с таким email уже существует")

    try:
        db.execute(delete(UserSession).where(UserSession.expires_at <= datetime.now(UTC)))
        user = create_user(db, payload.email, payload.password)
        raw_session_token = create_user_session(db, user)
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Аккаунт с таким email уже существует") from exc

    csrf_token = create_csrf_token()
    set_auth_cookies(response, raw_session_token, csrf_token)
    return AuthResponse(user=UserRead.model_validate(user), csrf_token=csrf_token)


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(require_csrf)])
def login(
    payload: Credentials,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    prevent_cache(response)
    user = authenticate_user(db, payload.email, payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный email или пароль")

    db.execute(delete(UserSession).where(UserSession.expires_at <= datetime.now(UTC)))
    raw_session_token = create_user_session(db, user)
    db.commit()
    csrf_token = create_csrf_token()
    set_auth_cookies(response, raw_session_token, csrf_token)
    return AuthResponse(user=UserRead.model_validate(user), csrf_token=csrf_token)


@router.get("/me", response_model=UserRead)
def me(response: Response, user: User = Depends(get_current_user)) -> User:
    prevent_cache(response)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def logout(
    response: Response,
    session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> Response:
    prevent_cache(response)
    db.delete(session)
    db.commit()
    clear_auth_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
