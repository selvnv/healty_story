from app.core.config import settings


def csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def register(client, email="person@example.com"):
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correct-horse-battery"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 201
    return response


def test_profile_is_created_and_can_be_updated(client):
    settings.registration_enabled = False
    register(client)

    initial = client.get("/api/v1/profile")
    assert initial.status_code == 200
    assert initial.json()["gender"] is None
    assert initial.json()["timezone"] == "UTC"
    assert initial.headers["cache-control"] == "no-store"

    token = csrf(client)
    updated = client.put(
        "/api/v1/profile",
        json={
            "gender": "prefer_not_to_say",
            "birth_date": "1995-05-14",
            "health_conditions": "  Мигрень  ",
            "timezone": "Europe/Helsinki",
        },
        headers={"X-CSRF-Token": token},
    )
    assert updated.status_code == 200
    assert updated.json()["gender"] == "prefer_not_to_say"
    assert updated.json()["birth_date"] == "1995-05-14"
    assert updated.json()["health_conditions"] == "Мигрень"
    assert updated.json()["timezone"] == "Europe/Helsinki"

    reread = client.get("/api/v1/profile").json()
    assert reread["health_conditions"] == "Мигрень"
    assert reread["timezone"] == "Europe/Helsinki"


def test_profile_requires_authentication_and_csrf_for_update(client):
    assert client.get("/api/v1/profile").status_code == 401
    register(client)
    response = client.put(
        "/api/v1/profile",
        json={"gender": None, "birth_date": None, "health_conditions": None, "timezone": "UTC"},
    )
    assert response.status_code == 403


def test_profile_rejects_invalid_timezone_and_future_birth_date(client):
    register(client)
    token = csrf(client)
    invalid_timezone = client.put(
        "/api/v1/profile",
        json={"gender": None, "birth_date": None, "health_conditions": None, "timezone": "Mars/Olympus"},
        headers={"X-CSRF-Token": token},
    )
    assert invalid_timezone.status_code == 422

    future_birth_date = client.put(
        "/api/v1/profile",
        json={"gender": None, "birth_date": "2999-01-01", "health_conditions": None, "timezone": "UTC"},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert future_birth_date.status_code == 422


def test_weight_records_can_be_added_listed_and_deleted(client):
    register(client)
    token = csrf(client)
    created = client.post(
        "/api/v1/weight",
        json={"weight_kg": "72.50"},
        headers={"X-CSRF-Token": token},
    )
    assert created.status_code == 201
    record = created.json()
    assert record["weight_kg"] == "72.50"
    assert record["measured_at"]

    listed = client.get("/api/v1/weight")
    assert listed.status_code == 200
    assert listed.headers["cache-control"] == "no-store"
    assert len(listed.json()) == 1
    assert listed.json()[0]["id"] == record["id"]

    deleted = client.delete(
        f"/api/v1/weight/{record['id']}",
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert deleted.status_code == 204
    assert client.get("/api/v1/weight").json() == []


def test_weight_record_cannot_be_accessed_by_another_user(client):
    settings.registration_enabled = True
    register(client, "first@example.com")
    created = client.post(
        "/api/v1/weight",
        json={"weight_kg": "70"},
        headers={"X-CSRF-Token": csrf(client)},
    )
    record_id = created.json()["id"]

    client.cookies.clear()
    register(client, "second@example.com")
    response = client.delete(
        f"/api/v1/weight/{record_id}",
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert response.status_code == 404
    assert client.get("/api/v1/weight").json() == []


def test_weight_validation_and_csrf(client):
    register(client)
    invalid = client.post("/api/v1/weight", json={"weight_kg": "0"}, headers={"X-CSRF-Token": csrf(client)})
    assert invalid.status_code == 422

    missing_csrf = client.post("/api/v1/weight", json={"weight_kg": "70"})
    assert missing_csrf.status_code == 403


def test_profile_data_is_isolated_between_users(client):
    settings.registration_enabled = True
    register(client, "first@example.com")
    client.put(
        "/api/v1/profile",
        json={
            "gender": "female",
            "birth_date": "1990-01-02",
            "health_conditions": "Private note",
            "timezone": "Europe/Helsinki",
        },
        headers={"X-CSRF-Token": csrf(client)},
    )

    client.cookies.clear()
    register(client, "second@example.com")
    other_profile = client.get("/api/v1/profile")
    assert other_profile.status_code == 200
    assert other_profile.json()["health_conditions"] is None
    assert other_profile.json()["birth_date"] is None
