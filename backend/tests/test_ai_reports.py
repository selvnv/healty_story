from datetime import date, timedelta
from unittest.mock import Mock

from app.core.config import settings
from app.modules.ai_reports import client as ai_client
from app.modules.ai_reports.schemas import ReportContent, ReportObservation
from app.modules.ai_reports.service import build_ai_input
from app.modules.journal.models import DailyEntry


def csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def register(client, email="reports@example.com", allow_additional=False):
    settings.registration_enabled = allow_additional
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correct-horse-battery"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 201
    return response


def save_entry(client, entry_date: date, mood: int, physical_state: int, comment=None):
    return client.put(
        f"/api/v1/journal/{entry_date.isoformat()}",
        json={"mood": mood, "physical_state": physical_state, "comment": comment},
        headers={"X-CSRF-Token": csrf(client)},
    )


def sample_content() -> ReportContent:
    return ReportContent(
        title="Наблюдения за период",
        overall_summary="В записях есть несколько оценок за выбранный период.",
        observations=[
            ReportObservation(
                title="Оценки менялись",
                description="В дневнике встречаются разные субъективные оценки.",
            )
        ],
        watch_points=["Можно продолжить наблюдать за динамикой."],
        specialist_discussion=[],
        limitations="Количество записей и субъективный характер оценок ограничивают выводы.",
    )


def test_reports_status_requires_auth_and_is_disabled_without_configuration(client):
    assert client.get("/api/v1/reports/status").status_code == 401
    register(client)
    response = client.get("/api/v1/reports/status")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "configured": False,
        "model": None,
        "prompt_version": "1.0",
    }



def test_ai_status_reports_configuration_without_exposing_provider_secret(client, monkeypatch):
    register(client)
    monkeypatch.setattr(settings, "ai_api_key", "very-private-provider-key")
    monkeypatch.setattr(settings, "ai_model", "configured-model")

    response = client.get("/api/v1/reports/status")
    assert response.status_code == 200
    assert response.json()["configured"] is True
    assert response.json()["model"] == "configured-model"
    assert "very-private-provider-key" not in response.text


def test_generation_returns_503_when_provider_is_not_configured(client):
    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today, 3, 3, "Обычный день")

    response = client.post(
        "/api/v1/reports",
        json={"preset": "30d", "consent": True},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert response.status_code == 503
    assert client.get("/api/v1/reports").json() == []



def test_report_generation_requires_explicit_consent_and_config(client, monkeypatch):
    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today, 3, 3, "Обычный день")

    monkeypatch.setattr(ai_client, "is_ai_configured", lambda: True)
    monkeypatch.setattr(settings, "ai_model", "test-model")

    no_consent = client.post(
        "/api/v1/reports",
        json={"preset": "30d", "consent": False},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert no_consent.status_code == 400

    no_csrf = client.post(
        "/api/v1/reports",
        json={"preset": "30d", "consent": True},
    )
    assert no_csrf.status_code == 403


def test_generate_store_list_read_delete_and_user_isolation(client, monkeypatch):
    register(client, "first-report@example.com")
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today - timedelta(days=2), 2, 3, "Немного устал")
    save_entry(client, today, 4, 4, "Сегодня чувствую себя хорошо")

    monkeypatch.setattr(ai_client, "is_ai_configured", lambda: True)
    monkeypatch.setattr(settings, "ai_model", "test-model")
    provider = Mock(return_value=sample_content())
    monkeypatch.setattr(ai_client, "generate_report", provider)

    response = client.post(
        "/api/v1/reports",
        json={"preset": "30d", "consent": True},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert response.status_code == 201
    report = response.json()
    assert report["entries_count"] == 2
    assert report["model"] == "test-model"
    assert report["content"]["title"] == "Наблюдения за период"
    provider_payload = provider.call_args.args[0]
    assert provider_payload["entries_count"] == 2
    assert "email" not in str(provider_payload)
    assert "user_id" not in str(provider_payload)
    assert provider_payload["detail_level"] == "daily_entries"

    listing = client.get("/api/v1/reports")
    assert listing.status_code == 200
    assert len(listing.json()) == 1
    assert listing.json()[0]["id"] == report["id"]

    detail = client.get(f"/api/v1/reports/{report['id']}")
    assert detail.status_code == 200
    assert detail.json()["content"]["limitations"]

    delete = client.delete(
        f"/api/v1/reports/{report['id']}",
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert delete.status_code == 204
    assert client.get("/api/v1/reports").json() == []

    # A different account must not be able to read or delete the first user's report.
    client.cookies.clear()
    register(client, "second-report@example.com", allow_additional=True)
    foreign_read = client.get(f"/api/v1/reports/{report['id']}")
    assert foreign_read.status_code == 404
    foreign_delete = client.delete(
        f"/api/v1/reports/{report['id']}",
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert foreign_delete.status_code == 404


def test_generation_rejects_empty_data_and_invalid_period(client, monkeypatch):
    register(client)
    monkeypatch.setattr(ai_client, "is_ai_configured", lambda: True)
    monkeypatch.setattr(settings, "ai_model", "test-model")
    empty = client.post(
        "/api/v1/reports",
        json={"preset": "30d", "consent": True},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert empty.status_code == 422
    assert "нет сохранённых записей" in empty.json()["detail"]

    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    reversed_period = client.post(
        "/api/v1/reports",
        json={
            "preset": "custom",
            "date_from": today.isoformat(),
            "date_to": (today - timedelta(days=1)).isoformat(),
            "consent": True,
        },
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert reversed_period.status_code == 422



def test_ai_client_uses_server_key_and_validates_provider_response(monkeypatch):
    import json

    from app.modules.ai_reports import client as provider_client

    monkeypatch.setattr(settings, "ai_api_key", "server-only-test-key")
    monkeypatch.setattr(settings, "ai_model", "mock-model")
    monkeypatch.setattr(settings, "ai_api_base_url", "https://provider.example/v1")

    content = sample_content().model_dump(mode="json")
    fake_response = Mock()
    fake_response.json.return_value = {
        "choices": [{"message": {"content": json.dumps(content, ensure_ascii=False)}}]
    }
    fake_response.raise_for_status.return_value = None
    request = Mock(return_value=fake_response)
    monkeypatch.setattr("app.modules.ai_reports.client.httpx.post", request)

    result = provider_client.generate_report({"entries_count": 1})
    assert result.title == "Наблюдения за период"
    args, kwargs = request.call_args
    assert args[0] == "https://provider.example/v1/chat/completions"
    assert kwargs["headers"]["Authorization"] == "Bearer server-only-test-key"
    assert kwargs["json"]["model"] == "mock-model"
    assert kwargs["json"]["response_format"] == {"type": "json_object"}


def test_ai_client_does_not_accept_invalid_provider_json(monkeypatch):
    from app.modules.ai_reports import client as provider_client

    monkeypatch.setattr(settings, "ai_api_key", "server-only-test-key")
    monkeypatch.setattr(settings, "ai_model", "mock-model")
    fake_response = Mock()
    fake_response.json.return_value = {"choices": [{"message": {"content": "not-json"}}]}
    fake_response.raise_for_status.return_value = None
    monkeypatch.setattr("app.modules.ai_reports.client.httpx.post", Mock(return_value=fake_response))

    try:
        provider_client.generate_report({"entries_count": 1})
    except provider_client.AIResponseError as exc:
        assert "неподдерживаемом формате" in str(exc)
    else:
        raise AssertionError("Expected AIResponseError")



def test_provider_timeout_is_reported_as_gateway_timeout_without_saving_report(client, monkeypatch):
    import httpx

    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today, 3, 3, "Обычный день")
    monkeypatch.setattr(ai_client, "is_ai_configured", lambda: True)
    monkeypatch.setattr(settings, "ai_model", "test-model")
    monkeypatch.setattr(
        ai_client,
        "generate_report",
        Mock(side_effect=ai_client.AITimeoutError("AI API не ответил за отведённое время")),
    )

    response = client.post(
        "/api/v1/reports",
        json={"preset": "30d", "consent": True},
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert response.status_code == 504
    assert client.get("/api/v1/reports").json() == []


def test_ai_client_maps_http_timeout_to_specific_timeout_error(monkeypatch):
    import httpx

    from app.modules.ai_reports import client as provider_client

    monkeypatch.setattr(settings, "ai_api_key", "server-only-test-key")
    monkeypatch.setattr(settings, "ai_model", "mock-model")
    monkeypatch.setattr(
        "app.modules.ai_reports.client.httpx.post",
        Mock(side_effect=httpx.ReadTimeout("timeout")),
    )
    try:
        provider_client.generate_report({"entries_count": 1})
    except provider_client.AITimeoutError:
        pass
    else:
        raise AssertionError("Expected AITimeoutError")



def test_long_history_uses_monthly_aggregates_and_evenly_sampled_comments(monkeypatch):
    monkeypatch.setattr(settings, "ai_max_comment_chars", 100)
    start = date(2024, 1, 1)
    entries = [
        DailyEntry(
            entry_date=start + timedelta(days=index),
            mood=(index % 4) + 1,
            physical_state=((index + 1) % 4) + 1,
            comment=f"Комментарий {index}",
        )
        for index in range(220)
    ]
    payload = build_ai_input(
        entries,
        period_start=start,
        period_end=start + timedelta(days=219),
    )
    assert payload["detail_level"] == "monthly_aggregates_and_sampled_comments"
    assert sum(item["entries_count"] for item in payload["monthly_summary"]) == 220
    assert len(payload["sampled_comments"]) == 60
    assert payload["sampled_comments"][0]["date"] == start.isoformat()
    assert payload["sampled_comments"][-1]["date"] == (start + timedelta(days=219)).isoformat()
