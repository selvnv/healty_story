"""One-time account verification / recovery tokens and optional SMTP delivery."""
import logging
import smtplib
import ssl
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage

from sqlalchemy import delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_session_token, hash_session_token
from app.modules.auth.models import AccountToken, User

logger = logging.getLogger(__name__)
VERIFY = "email-verify"
RESET = "password-reset"
TTL_MINUTES = 30


def clear_tokens(db: Session, user_id, purpose: str | None = None) -> None:
    stmt = delete(AccountToken).where(AccountToken.user_id == user_id)
    if purpose is not None:
        stmt = stmt.where(AccountToken.purpose == purpose)
    db.execute(stmt)


def issue_token(db: Session, user: User, purpose: str) -> str:
    """Caller holds a row lock on User and commits before mailing the link."""
    now = datetime.now(UTC)
    db.execute(delete(AccountToken).where(AccountToken.expires_at <= now))
    raw = create_session_token()
    db.add(AccountToken(
        token_hash=hash_session_token(raw),
        user_id=user.id,
        purpose=purpose,
        expires_at=now + timedelta(minutes=TTL_MINUTES),
    ))
    return raw


def find_token(db: Session, raw: str, purpose: str) -> AccountToken | None:
    return db.scalar(select(AccountToken).where(
        AccountToken.token_hash == hash_session_token(raw),
        AccountToken.purpose == purpose,
        AccountToken.expires_at > datetime.now(UTC),
    ).execution_options(populate_existing=True))


def send_email(recipient: str, subject: str, message: str) -> None:
    """Never include recipients, link tokens or SMTP secrets in logs."""
    if not settings.email_recovery_available:
        return
    try:
        mail = EmailMessage()
        mail["From"] = settings.smtp_from
        mail["To"] = recipient
        mail["Subject"] = subject
        mail.set_content(message)
        context = ssl.create_default_context()
        options = dict(host=settings.smtp_host, port=settings.smtp_port, timeout=settings.smtp_timeout_seconds)
        smtp = (smtplib.SMTP_SSL(**options, context=context) if settings.smtp_transport == "ssl"
                else smtplib.SMTP(**options))
        with smtp:
            if settings.smtp_transport == "starttls":
                smtp.ehlo()
                smtp.starttls(context=context)
                smtp.ehlo()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
            smtp.send_message(mail)
    except Exception:
        # SMTP errors may contain addresses or credentials; do not log exception text.
        logger.warning("Account email delivery failed; check SMTP configuration")


def mail_token(recipient: str, raw: str, purpose: str) -> None:
    if purpose == VERIFY:
        link = f"{settings.app_public_url}/verify-email#token={raw}"
        subject = "Health Tracker — подтверждение email"
        action = "Открой ссылку в браузере, где выполнен вход в твой аккаунт:"
    else:
        link = f"{settings.app_public_url}/reset-password#token={raw}"
        subject = "Health Tracker — восстановление пароля"
        action = "Открой ссылку, чтобы задать новый пароль:"
    send_email(recipient, subject, f"{action}\n\n{link}\n\nСсылка действует {TTL_MINUTES} минут и используется один раз. Если ты не запрашивал действие, проигнорируй письмо.")


def send_password_notice(recipient: str) -> None:
    send_email(recipient, "Health Tracker — пароль изменён",
               "Пароль аккаунта изменён. Все прежние сеансы завершены. Если это сделал не ты, воспользуйся восстановлением пароля или свяжись с владельцем сервиса.")


def request_reset_in_background(engine: Engine, email: str) -> None:
    """Run for both known and unknown addresses AFTER the HTTP response.

    The request does not reveal account existence or SMTP delivery timing.
    Only a previously verified mailbox is eligible for reset.
    """
    try:
        with Session(engine, expire_on_commit=False) as db:
            user = db.scalar(select(User).where(User.email == email).with_for_update())
            if user is None or not user.is_active or not user.email_verified:
                return
            raw = issue_token(db, user, RESET)
            recipient = user.email
            db.commit()
        mail_token(recipient, raw, RESET)
    except Exception:
        logger.warning("Account recovery request could not be processed")
