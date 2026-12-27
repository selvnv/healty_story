from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, hash_session_token, verify_password
from app.modules.auth.models import AuthRegistrationState, User, UserSession
from app.modules.auth.rate_limit import upsert


# One process-local dummy Argon2 hash for nonexistent-account timing.
DUMMY_PASSWORD_HASH = hash_password("not-a-real-account-password")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def registration_is_available(db: Session) -> bool:
    return settings.registration_enabled or db.get(AuthRegistrationState, 1) is None


def reserve_registration(db: Session) -> bool:
    # Atomically claim the one-time bootstrap inside the registration transaction.
    stmt = upsert(db, AuthRegistrationState).values(id=1).on_conflict_do_nothing().returning(AuthRegistrationState.id)
    claimed = db.execute(stmt).scalar_one_or_none()
    return settings.registration_enabled or claimed is not None


def lock_user(db: Session, user_id) -> User | None:
    return db.scalar(
        select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)
    )


def revoke_user_sessions(db: Session, user: User) -> None:
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))


def create_user(db: Session, email: str, password: str) -> User:
    user = User(email=normalize_email(email), password_hash=hash_password(password))
    db.add(user)
    db.flush()
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    # Serialize credential changes with session issuance; otherwise a concurrent
    # successful login using an old password could recreate a revoked session.
    user = db.scalar(select(User).where(User.email == normalize_email(email)).with_for_update())
    if user is None or not user.is_active:
        verify_password(password, DUMMY_PASSWORD_HASH)
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_user_session(db: Session, user: User) -> str:
    from app.core.security import create_session_token

    raw_token = create_session_token()
    session = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(raw_token),
        expires_at=datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours),
    )
    db.add(session)
    return raw_token
