from datetime import UTC, date, datetime, timedelta

from app.core.config import settings
from app.modules.auth.models import User
from app.modules.journal.service import local_date_for_user


def csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def register(client, email="journal@example.com", allow_additional=False):
    settings.registration_enabled = allow_additional
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correct-horse-battery"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 201
    return response


def save_headers(client):
    return {"X-CSRF-Token": csrf(client)}


def test_today_entry_is_empty_then_can_be_created_and_updated(client):
    register(client)

    today = client.get("/api/v1/journal/today")
    assert today.status_code == 200
    assert today.json()["entry"] is None
    entry_date = today.json()["entry_date"]

    created = client.put(
        f"/api/v1/journal/{entry_date}",
        json={"mood": 3, "physical_state": 2, "comment": "  Немного устал  "},
        headers=save_headers(client),
    )
    assert created.status_code == 200
    first = created.json()
    assert first["entry_date"] == entry_date
    assert first["mood"] == 3
    assert first["physical_state"] == 2
    assert first["comment"] == "Немного устал"

    updated = client.put(
        f"/api/v1/journal/{entry_date}",
        json={"mood": 4, "physical_state": 4, "comment": ""},
        headers=save_headers(client),
    )
    assert updated.status_code == 200
    assert updated.json()["id"] == first["id"]
    assert updated.json()["mood"] == 4
    assert updated.json()["physical_state"] == 4
    assert updated.json()["comment"] is None

    reread = client.get("/api/v1/journal/today").json()
    assert reread["entry"]["id"] == first["id"]
    assert reread["entry"]["mood"] == 4


def test_journal_requires_auth_and_csrf_for_writes(client):
    assert client.get("/api/v1/journal/today").status_code == 401
    register(client)
    today = client.get("/api/v1/journal/today").json()["entry_date"]
    no_csrf = client.put(
        f"/api/v1/journal/{today}",
        json={"mood": 2, "physical_state": 2, "comment": None},
    )
    assert no_csrf.status_code == 403


def test_journal_validates_scale_and_comment_length(client):
    register(client)
    today = client.get("/api/v1/journal/today").json()["entry_date"]

    for payload in (
        {"mood": 0, "physical_state": 2, "comment": None},
        {"mood": 5, "physical_state": 2, "comment": None},
        {"mood": 2, "physical_state": 5, "comment": None},
        {"mood": 2, "physical_state": 2, "comment": "x" * 3001},
    ):
        response = client.put(
            f"/api/v1/journal/{today}",
            json=payload,
            headers=save_headers(client),
        )
        assert response.status_code == 422


def test_future_entry_is_rejected(client):
    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    future = today + timedelta(days=1)
    response = client.put(
        f"/api/v1/journal/{future.isoformat()}",
        json={"mood": 3, "physical_state": 3, "comment": None},
        headers=save_headers(client),
    )
    assert response.status_code == 422


def test_history_can_filter_period_and_open_empty_date(client):
    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    headers = save_headers(client)
    for days_ago, mood in ((0, 4), (2, 3), (5, 1)):
        client.put(
            f"/api/v1/journal/{(today - timedelta(days=days_ago)).isoformat()}",
            json={"mood": mood, "physical_state": 2, "comment": None},
            headers=headers,
        )

    listed = client.get(
        f"/api/v1/journal?from={(today - timedelta(days=3)).isoformat()}&to={today.isoformat()}&limit=20"
    )
    assert listed.status_code == 200
    assert [row["mood"] for row in listed.json()] == [4, 3]
    assert listed.headers["cache-control"] == "no-store"

    missing = client.get(f"/api/v1/journal/{(today - timedelta(days=1)).isoformat()}")
    assert missing.status_code == 200
    assert missing.json() is None

    invalid_period = client.get(
        f"/api/v1/journal?from={today.isoformat()}&to={(today - timedelta(days=1)).isoformat()}"
    )
    assert invalid_period.status_code == 422


def test_journal_entries_are_isolated_between_users(client):
    settings.registration_enabled = True
    register(client, "first-journal@example.com", allow_additional=True)
    today = client.get("/api/v1/journal/today").json()["entry_date"]
    created = client.put(
        f"/api/v1/journal/{today}",
        json={"mood": 4, "physical_state": 4, "comment": "Private"},
        headers=save_headers(client),
    )
    assert created.status_code == 200

    client.cookies.clear()
    register(client, "second-journal@example.com", allow_additional=True)
    assert client.get("/api/v1/journal/today").json()["entry"] is None
    assert client.get("/api/v1/journal").json() == []
    assert client.get(f"/api/v1/journal/{today}").json() is None


def test_local_date_uses_users_timezone():
    user = User(timezone="America/Los_Angeles")
    near_midnight_utc = datetime(2026, 12, 26, 1, 15, tzinfo=UTC)
    assert local_date_for_user(user, near_midnight_utc) == date(2026, 12, 25)

    user.timezone = "Europe/Helsinki"
    assert local_date_for_user(user, near_midnight_utc) == date(2026, 12, 26)
