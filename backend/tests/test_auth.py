import pytest

from app.core.config import settings


def get_csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"X-CSRF-Token": token}


def test_first_user_can_register_and_session_is_created(client):
    settings.registration_enabled = False
    csrf = get_csrf(client)

    response = client.post(
        "/api/v1/auth/register",
        json={"email": "Person@example.com", "password": "correct-horse-battery"},
        headers=auth_headers(csrf),
    )

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "person@example.com"
    assert "health_tracker_session" in response.cookies
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.get("/api/v1/auth/registration-status").json()["registration_available"] is False


def test_registration_is_closed_after_first_user_when_disabled(client):
    settings.registration_enabled = False
    csrf = get_csrf(client)
    first = client.post(
        "/api/v1/auth/register",
        json={"email": "first@example.com", "password": "correct-horse-battery"},
        headers=auth_headers(csrf),
    )
    assert first.status_code == 201

    # Clear cookies to simulate a second visitor.
    client.cookies.clear()
    csrf = get_csrf(client)
    second = client.post(
        "/api/v1/auth/register",
        json={"email": "second@example.com", "password": "another-correct-password"},
        headers=auth_headers(csrf),
    )
    assert second.status_code == 403


def test_login_and_logout(client):
    settings.registration_enabled = False
    csrf = get_csrf(client)
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": "person@example.com", "password": "correct-horse-battery"},
        headers=auth_headers(csrf),
    )
    assert registered.status_code == 201

    client.cookies.clear()
    csrf = get_csrf(client)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "PERSON@example.com", "password": "correct-horse-battery"},
        headers=auth_headers(csrf),
    )
    assert login.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200

    csrf_after_login = login.json()["csrf_token"]
    logout = client.post("/api/v1/auth/logout", headers=auth_headers(csrf_after_login))
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_login_rejects_wrong_password(client):
    settings.registration_enabled = False
    csrf = get_csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "person@example.com", "password": "correct-horse-battery"},
        headers=auth_headers(csrf),
    )
    assert response.status_code == 201

    client.cookies.clear()
    csrf = get_csrf(client)
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "person@example.com", "password": "wrong-password-123"},
        headers=auth_headers(csrf),
    )
    assert response.status_code == 401


def test_mutating_auth_route_requires_csrf(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "person@example.com", "password": "correct-horse-battery"},
    )
    assert response.status_code == 403


def test_registration_does_not_return_password_or_hash(client):
    csrf = get_csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "safe@example.com", "password": "correct-horse-battery"},
        headers=auth_headers(csrf),
    )
    assert response.status_code == 201
    assert "password" not in response.json()["user"]
    assert "password_hash" not in response.json()["user"]


def test_csrf_token_must_match_signed_cookie(client):
    csrf = get_csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "person@example.com", "password": "correct-horse-battery"},
        headers=auth_headers(csrf + "tampered"),
    )
    assert response.status_code == 403


def test_password_must_be_at_least_twelve_characters(client):
    csrf = get_csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "person@example.com", "password": "short"},
        headers=auth_headers(csrf),
    )
    assert response.status_code == 422


def test_production_settings_reject_placeholder_secret():
    import pytest
    from pydantic import ValidationError

    from app.core.config import Settings

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_environment="production",
            secret_key="replace_with_a_unique_random_secret_key",
            secure_cookies=True,
        )


def test_auth_rejects_cross_origin_state_change(client):
    csrf = get_csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "person@example.com", "password": "correct-horse-battery"},
        headers={**auth_headers(csrf), "Origin": "https://attacker.example"},
    )
    assert response.status_code == 403


@pytest.mark.parametrize("port", [10002, 5173])
def test_auth_accepts_same_origin_when_request_uses_non_default_port(client, port):
    """The reverse proxy must preserve Host's port for CSRF Origin checks."""
    csrf = get_csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "local@example.com", "password": "correct-horse-battery"},
        headers={
            **auth_headers(csrf),
            "Host": f"localhost:{port}",
            "Origin": f"http://localhost:{port}",
        },
    )
    assert response.status_code == 201
