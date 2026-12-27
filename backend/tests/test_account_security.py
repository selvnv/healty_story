from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.config import Settings, settings
from app.core.database import get_db
from app.core.security import hash_session_token
from app.main import app
from app.modules.ai_reports.models import AIReport
from app.modules.auth import recovery
from app.modules.auth.models import AccountToken, AuthRateLimit, User, UserSession
from app.modules.auth.rate_limit import rate_key
from app.modules.journal.models import DailyEntry
from app.modules.profile.models import Profile
from app.modules.weight.models import WeightRecord

AUTH = "/api/v1/auth"
OLD = "correct-horse-battery"
NEW = "new-correct-password"
EMAIL = "person@example.com"


def send(client, endpoint, payload, method="POST"):
    csrf = client.get(AUTH + "/csrf").json()["csrf_token"]
    return client.request(method, AUTH + endpoint, json=payload, headers={"X-CSRF-Token": csrf})


def register(client, email=EMAIL):
    response = send(client, "/register", {"email": email, "password": OLD})
    assert response.status_code == 201, response.text
    return response.json()["user"]["id"]


def login(client, email=EMAIL, password=OLD):
    return send(client, "/login", {"email": email, "password": password})


@contextmanager
def database():
    with contextmanager(app.dependency_overrides[get_db])() as session:
        yield session


@pytest.fixture
def mail(monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "mail.invalid")
    monkeypatch.setattr(settings, "smtp_from", "tracker@example.invalid")
    monkeypatch.setattr(settings, "app_public_url", "https://tracker.example.invalid")
    sent = []
    monkeypatch.setattr(recovery, "send_email", lambda *args: sent.append(args))
    return sent


def last_token(mail, route):
    link = next(line for line in mail[-1][2].splitlines() if f"/{route}#" in line)
    return parse_qs(urlsplit(link).fragment)["token"][0]


def verify_mail(client, mail):
    assert send(client, "/request-email-verification", {"current_password": OLD}).status_code == 202
    token = last_token(mail, "verify-email")
    response = send(client, "/verify-email", {"token": token})
    assert response.status_code == 200 and response.json()["email_verified"]
    return token


def test_login_rate_limit_normalized_account_and_fixed_expiry(client):
    register(client)
    client.cookies.clear()
    for _ in range(5):
        assert login(client, password="wrong-password-123").status_code == 401
    blocked = login(client, email=EMAIL.upper())
    assert blocked.status_code == 429
    assert 0 < int(blocked.headers["retry-after"]) <= 900
    with database() as db:
        limit = db.get(AuthRateLimit, rate_key("login", EMAIL))
        deadline = limit.expires_at
        assert limit.attempts == 5
    assert login(client).status_code == 429
    with database() as db:
        limit = db.get(AuthRateLimit, rate_key("login", EMAIL))
        assert limit.expires_at == deadline
        db.execute(update(AuthRateLimit).where(AuthRateLimit.key == limit.key).values(
            expires_at=datetime.now(UTC) - timedelta(seconds=1)))
        db.commit()
    assert login(client).status_code == 200
    with database() as db:
        assert db.get(AuthRateLimit, rate_key("login", EMAIL)) is None


def test_unknown_account_same_limit_and_other_account_can_login(client, monkeypatch):
    monkeypatch.setattr(settings, "registration_enabled", True)
    register(client)
    client.cookies.clear()
    register(client, "other@example.com")
    client.cookies.clear()
    for _ in range(5):
        assert login(client, "unknown@example.com").status_code == 401
    assert login(client, "UNKNOWN@example.com").status_code == 429
    assert login(client, "other@example.com").status_code == 200


def test_change_password_requires_reauth_and_revokes_all_sessions(client):
    register(client)
    with TestClient(app) as second:
        assert login(second).status_code == 200
        assert send(client, "/change-password", {"current_password": "wrong", "new_password": NEW}).status_code == 403
        assert client.get(AUTH + "/me").status_code == 200
        assert client.post(AUTH + "/change-password", json={"current_password": OLD, "new_password": NEW}).status_code == 403
        assert send(client, "/change-password", {"current_password": OLD, "new_password": OLD}).status_code == 422
        assert send(client, "/change-password", {"current_password": OLD, "new_password": NEW}).status_code == 204
        assert client.get(AUTH + "/me").status_code == 401
        assert second.get(AUTH + "/me").status_code == 401
        assert login(client).status_code == 401
        assert login(client, password=NEW).status_code == 200


def test_validation_never_echoes_submitted_password_or_token(client):
    response = send(client, "/login", {"email": EMAIL, "password": "secret"})
    assert response.status_code == 422
    assert '"input"' not in response.text and '"secret"' not in response.text
    response = send(client, "/reset-password", {"token": "private-token", "new_password": NEW})
    assert response.status_code == 422 and "private-token" not in response.text


def test_recovery_disabled_without_mail(client):
    assert client.get(AUTH + "/recovery-status").json() == {"available": False}
    assert send(client, "/forgot-password", {"email": EMAIL}).status_code == 503


def test_recovery_uses_verified_mailbox_single_use_hash_and_revokes_sessions(client, mail):
    register(client)
    # No account existence or verified status is disclosed.
    unknown = send(client, "/forgot-password", {"email": "unknown@example.com"})
    unverified = send(client, "/forgot-password", {"email": EMAIL})
    assert unknown.status_code == unverified.status_code == 202
    assert unknown.json() == unverified.json()
    assert mail == []
    verification = verify_mail(client, mail)
    assert send(client, "/verify-email", {"token": verification}).status_code == 400
    with TestClient(app) as second:
        assert login(second).status_code == 200
        requested = send(second, "/forgot-password", {"email": EMAIL})
        assert requested.json() == unknown.json()
        raw = last_token(mail, "reset-password")
        with database() as db:
            stored = db.get(AccountToken, hash_session_token(raw))
            assert stored is not None and stored.purpose == recovery.RESET
            assert db.get(AccountToken, raw) is None
        assert send(second, "/reset-password", {"token": verification, "new_password": NEW}).status_code == 400
        assert send(second, "/reset-password", {"token": raw, "new_password": NEW}).status_code == 204
        assert client.get(AUTH + "/me").status_code == 401
        assert second.get(AUTH + "/me").status_code == 401
        assert send(second, "/reset-password", {"token": raw, "new_password": "third-password-123"}).status_code == 400
        assert login(second).status_code == 401
        assert login(second, password=NEW).status_code == 200
        assert "пароль изменён" in mail[-1][1]


def test_verification_requires_session_for_same_account(client, mail, monkeypatch):
    monkeypatch.setattr(settings, "registration_enabled", True)
    register(client)
    assert send(client, "/request-email-verification", {"current_password": OLD}).status_code == 202
    raw = last_token(mail, "verify-email")
    with TestClient(app) as stranger:
        assert send(stranger, "/verify-email", {"token": raw}).status_code == 401
        register(stranger, "other@example.com")
        assert send(stranger, "/verify-email", {"token": raw}).status_code == 400
    assert send(client, "/verify-email", {"token": raw}).status_code == 200


def test_expired_reset_token_and_password_change_revocation(client, mail):
    register(client)
    verify_mail(client, mail)
    assert send(client, "/forgot-password", {"email": EMAIL}).status_code == 202
    raw = last_token(mail, "reset-password")
    with database() as db:
        db.execute(update(AccountToken).where(AccountToken.token_hash == hash_session_token(raw)).values(
            expires_at=datetime.now(UTC) - timedelta(seconds=1)))
        db.commit()
    assert send(client, "/reset-password", {"token": raw, "new_password": NEW}).status_code == 400
    assert send(client, "/forgot-password", {"email": EMAIL}).status_code == 202
    fresh = last_token(mail, "reset-password")
    assert send(client, "/change-password", {"current_password": OLD, "new_password": NEW}).status_code == 204
    assert send(client, "/reset-password", {"token": fresh, "new_password": "third-password-123"}).status_code == 400


def test_password_recovery_request_rate_limit(client, mail):
    for _ in range(3):
        assert send(client, "/forgot-password", {"email": EMAIL}).status_code == 202
    assert send(client, "/forgot-password", {"email": EMAIL.upper()}).status_code == 429


def test_delete_account_cascades_and_preserves_other_user(client, mail, monkeypatch):
    monkeypatch.setattr(settings, "registration_enabled", True)
    first_id = register(client)
    verify_mail(client, mail)
    assert send(client, "/forgot-password", {"email": EMAIL}).status_code == 202
    with TestClient(app) as other:
        second_id = register(other, "other@example.com")
        with database() as db:
            users = db.scalars(select(User)).all()
            for u in users:
                db.add_all([
                    Profile(user_id=u.id, health_conditions="synthetic test"),
                    DailyEntry(user_id=u.id, entry_date=date.today(), mood=3, physical_state=3),
                    WeightRecord(user_id=u.id, weight_kg=72.5),
                    AIReport(user_id=u.id, period_start=date.today(), period_end=date.today(), entries_count=1,
                             model="test", prompt_version="1", content={"test": True}),
                ])
            db.commit()

        assert send(client, "/account", {"current_password": OLD, "confirm": False}, "DELETE").status_code == 422
        assert send(client, "/account", {"current_password": "wrong", "confirm": True}, "DELETE").status_code == 403
        assert client.request("DELETE", AUTH + "/account", json={"current_password": OLD, "confirm": True}).status_code == 403
        with TestClient(app) as second_session:
            assert login(second_session).status_code == 200
            assert send(client, "/account", {"current_password": OLD, "confirm": True}, "DELETE").status_code == 204
            assert second_session.get(AUTH + "/me").status_code == 401
        assert client.get(AUTH + "/me").status_code == 401
        assert other.get(AUTH + "/me").json()["id"] == second_id
        with database() as db:
            assert [str(u.id) for u in db.scalars(select(User))] == [second_id]
            for model in (Profile, DailyEntry, WeightRecord, AIReport, UserSession, AccountToken):
                assert all(str(row.user_id) != first_id for row in db.scalars(select(model)))
                if model in (Profile, DailyEntry, WeightRecord, AIReport):
                    assert len(db.scalars(select(model)).all()) == 1
        monkeypatch.setattr(settings, "registration_enabled", False)
        assert send(other, "/account", {"current_password": OLD, "confirm": True}, "DELETE").status_code == 204
        assert other.get(AUTH + "/registration-status").json()["registration_available"] is False
        assert send(other, "/register", {"email": "new@example.com", "password": OLD}).status_code == 403


def test_recovery_url_must_be_https_outside_local_development():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_public_url="http://example.com")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_public_url="https://example.com/?token=bad")
