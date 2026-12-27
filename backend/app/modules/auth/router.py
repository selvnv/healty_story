from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_csrf_token, hash_password, verify_password
from app.modules.auth.dependencies import get_current_session, get_current_user, require_csrf
from app.modules.auth.models import User, UserSession
from app.modules.auth.schemas import (
    AccountDeletion, AuthResponse, Credentials, EmailPayload, PasswordChange, PasswordConfirmation,
    PasswordReset, RecoveryStatus, RegistrationStatus, TokenPayload, UserRead,
)
from app.modules.auth.service import (
    authenticate_user,
    create_user,
    create_user_session,
    registration_is_available,
    reserve_registration,
    lock_user,
    revoke_user_sessions,
)

from app.modules.auth.rate_limit import clear_rate, limit_auth, reserve
from app.modules.auth.recovery import (
    RESET, VERIFY, clear_tokens, find_token, issue_token, mail_token,
    request_reset_in_background, send_password_notice,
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
    reserve(db, "register-global", 20, 900)
    if not registration_is_available(db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Регистрация новых аккаунтов отключена")

    existing_user = db.scalar(select(User).where(User.email == payload.email))
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Аккаунт с таким email уже существует")

    try:
        if not reserve_registration(db):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Регистрация новых аккаунтов отключена")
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
    limit_auth(db, "login", payload.email)
    user = authenticate_user(db, payload.email, payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный email или пароль")

    db.execute(delete(UserSession).where(UserSession.expires_at <= datetime.now(UTC)))
    raw_session_token = create_user_session(db, user)
    clear_rate(db, "login", payload.email)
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


def require_recent_password(
    db: Session, session: UserSession, password: str
) -> User:
    # Reserve separately, then lock the user and verify that this session still
    # exists after another device may have changed/reset the password.
    email = session.user.email
    user_id, session_id = session.user_id, session.id
    limit_auth(db, "account", email)
    user = lock_user(db, user_id)
    active_session = db.scalar(
        select(UserSession.id).where(
            UserSession.id == session_id,
            UserSession.user_id == user_id,
            UserSession.expires_at > datetime.now(UTC),
        )
    )
    if user is None or not user.is_active or active_session is None:
        raise HTTPException(status_code=401, detail="Сессия истекла или недействительна")
    if not verify_password(password, user.password_hash):
        raise HTTPException(status_code=403, detail="Неверный текущий пароль")
    clear_rate(db, "account", email)
    return user


@router.post("/change-password", status_code=204, dependencies=[Depends(require_csrf)])
def change_password(
    payload: PasswordChange,
    response: Response,
    background: BackgroundTasks,
    session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> Response:
    prevent_cache(response)
    user = require_recent_password(db, session, payload.current_password)
    if payload.new_password == payload.current_password:
        db.commit()
        raise HTTPException(status_code=422, detail="Новый пароль должен отличаться от текущего")
    user.password_hash = hash_password(payload.new_password)
    revoke_user_sessions(db, user)
    clear_tokens(db, user.id)
    clear_rate(db, "login", user.email)
    db.commit()
    if user.email_verified and settings.email_recovery_available:
        background.add_task(send_password_notice, user.email)
    clear_auth_cookies(response)
    response.status_code = 204
    return response


@router.delete("/account", status_code=204, dependencies=[Depends(require_csrf)])
def delete_account(
    payload: AccountDeletion,
    response: Response,
    session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> Response:
    prevent_cache(response)
    if not payload.confirm:
        raise HTTPException(status_code=422, detail="Подтверди безвозвратное удаление аккаунта")
    user = require_recent_password(db, session, payload.current_password)
    # All user-owned tables have ON DELETE CASCADE; a single transaction removes
    # the account, sessions, profile, weights, journal entries and AI reports.
    for scope in ("login", "account", "recovery-request", "email-verify"):
        clear_rate(db, scope, user.email)
    db.execute(delete(User).where(User.id == user.id))
    db.commit()
    clear_auth_cookies(response)
    response.status_code = 204
    return response



@router.get("/recovery-status", response_model=RecoveryStatus)
def recovery_status(response: Response) -> RecoveryStatus:
    prevent_cache(response)
    return RecoveryStatus(available=settings.email_recovery_available)


def require_mail() -> None:
    if not settings.email_recovery_available:
        raise HTTPException(status_code=503, detail="Восстановление по email пока не настроено")


@router.post("/request-email-verification", status_code=202, dependencies=[Depends(require_csrf)])
def request_email_verification(
    payload: PasswordConfirmation,
    response: Response,
    background: BackgroundTasks,
    session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    prevent_cache(response)
    require_mail()
    email = session.user.email
    limit_auth(db, "email-verify", email, limit=3)
    user = require_recent_password(db, session, payload.current_password)
    if not user.email_verified:
        raw = issue_token(db, user, VERIFY)
        background.add_task(mail_token, user.email, raw, VERIFY)
    db.commit()
    return {"message": "Если адрес ещё не подтверждён, письмо будет отправлено."}


@router.post("/verify-email", response_model=UserRead, dependencies=[Depends(require_csrf)])
def verify_email(
    payload: TokenPayload,
    response: Response,
    session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> User:
    prevent_cache(response)
    require_mail()
    user_id, session_id = session.user_id, session.id
    reserve(db, "verify-email-global", 60, 60)
    user = lock_user(db, user_id)
    active_session = db.scalar(select(UserSession.id).where(
        UserSession.id == session_id, UserSession.expires_at > datetime.now(UTC)
    ))
    if user is None or not user.is_active or active_session is None:
        raise HTTPException(status_code=401, detail="Сессия истекла или недействительна")
    token = find_token(db, payload.token, VERIFY)
    if token is None or token.user_id != user.id:
        raise HTTPException(status_code=400, detail="Ссылка недействительна или истекла")
    user.email_verified = True
    clear_tokens(db, user.id, VERIFY)
    db.commit()
    return user


@router.post("/forgot-password", status_code=202, dependencies=[Depends(require_csrf)])
def forgot_password(
    payload: EmailPayload,
    response: Response,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    prevent_cache(response)
    require_mail()
    limit_auth(db, "recovery-request", payload.email, limit=3)
    background.add_task(request_reset_in_background, db.get_bind(), payload.email)
    return {"message": "Если адрес принадлежит подтверждённому аккаунту, письмо будет отправлено."}


@router.post("/reset-password", status_code=204, dependencies=[Depends(require_csrf)])
def reset_password(
    payload: PasswordReset,
    response: Response,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
) -> Response:
    prevent_cache(response)
    require_mail()
    reserve(db, "recovery-reset-global", 60, 60)
    token = find_token(db, payload.token, RESET)
    if token is None:
        raise HTTPException(status_code=400, detail="Ссылка недействительна или истекла")
    user = lock_user(db, token.user_id)
    # Recheck under the user lock: a parallel reset, deletion, or password
    # change may already have consumed/revoked this token.
    token = find_token(db, payload.token, RESET)
    if user is None or not user.is_active or not user.email_verified or token is None or token.user_id != user.id:
        raise HTTPException(status_code=400, detail="Ссылка недействительна или истекла")
    user.password_hash = hash_password(payload.new_password)
    revoke_user_sessions(db, user)
    clear_tokens(db, user.id)
    for scope in ("login", "account", "recovery-request"):
        clear_rate(db, scope, user.email)
    db.commit()
    background.add_task(send_password_notice, user.email)
    clear_auth_cookies(response)
    response.status_code = 204
    return response
