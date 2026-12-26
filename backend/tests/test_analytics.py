import csv
import io
import json
from datetime import date, timedelta

from app.core.config import settings


def csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def register(client, email="analytics@example.com", allow_additional=False):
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


def test_analytics_summary_uses_local_period_and_only_saved_entries(client):
    register(client)
    profile = client.get("/api/v1/profile").json()
    profile.update({"timezone": "Europe/Helsinki"})
    updated = client.put(
        "/api/v1/profile",
        json={
            "gender": profile["gender"],
            "birth_date": profile["birth_date"],
            "health_conditions": profile["health_conditions"],
            "timezone": "Europe/Helsinki",
        },
        headers={"X-CSRF-Token": csrf(client)},
    )
    assert updated.status_code == 200

    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today - timedelta(days=5), 1, 2, "Ниже среднего")
    save_entry(client, today - timedelta(days=2), 3, 4, "Хороший день")
    save_entry(client, today, 4, 3)

    response = client.get("/api/v1/analytics/summary?preset=30d")
    assert response.status_code == 200
    body = response.json()
    assert body["timezone"] == "Europe/Helsinki"
    assert body["period_start"] == (today - timedelta(days=29)).isoformat()
    assert body["period_end"] == today.isoformat()
    assert body["entries_count"] == 3
    assert body["mood_average"] == 2.67
    assert body["physical_state_average"] == 3.0
    assert [point["entry_date"] for point in body["points"]] == [
        (today - timedelta(days=5)).isoformat(),
        (today - timedelta(days=2)).isoformat(),
        today.isoformat(),
    ]
    assert [item["count"] for item in body["mood_distribution"]] == [1, 0, 1, 1]
    assert response.headers["cache-control"] == "no-store"


def test_analytics_custom_and_all_time_periods(client):
    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today - timedelta(days=40), 2, 2)
    save_entry(client, today - timedelta(days=3), 4, 4)

    all_time = client.get("/api/v1/analytics/summary?preset=all")
    assert all_time.status_code == 200
    assert all_time.json()["period_start"] == (today - timedelta(days=40)).isoformat()
    assert all_time.json()["entries_count"] == 2

    custom = client.get(
        f"/api/v1/analytics/summary?preset=custom&from={(today - timedelta(days=5)).isoformat()}&to={today.isoformat()}"
    )
    assert custom.status_code == 200
    assert custom.json()["entries_count"] == 1
    assert custom.json()["mood_average"] == 4.0

    missing_bound = client.get("/api/v1/analytics/summary?preset=custom&from=2026-01-01")
    assert missing_bound.status_code == 422
    reversed_period = client.get(
        f"/api/v1/analytics/summary?preset=custom&from={today.isoformat()}&to={(today - timedelta(days=1)).isoformat()}"
    )
    assert reversed_period.status_code == 422
    future_period = client.get(
        f"/api/v1/analytics/summary?preset=custom&from={today.isoformat()}&to={(today + timedelta(days=1)).isoformat()}"
    )
    assert future_period.status_code == 422


def test_analytics_requires_authentication(client):
    assert client.get("/api/v1/analytics/summary").status_code == 401
    assert client.get("/api/v1/analytics/export?format=csv").status_code == 401


def test_csv_export_is_filtered_and_neutralizes_spreadsheet_formulas(client):
    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today - timedelta(days=1), 2, 3, "=HYPERLINK(\"https://example.com\")")
    save_entry(client, today, 4, 4, "Обычный комментарий")

    response = client.get(
        f"/api/v1/analytics/export?format=csv&from={today.isoformat()}&to={today.isoformat()}"
    )
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment; filename=" in response.headers["content-disposition"]
    assert response.content.startswith(b"\xef\xbb\xbf")
    content = response.content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(content)))
    assert len(rows) == 2
    assert rows[1][0] == today.isoformat()
    assert rows[1][5] == "Обычный комментарий"

    all_rows = client.get("/api/v1/analytics/export?format=csv")
    all_content = all_rows.content.decode("utf-8-sig")
    all_parsed = list(csv.reader(io.StringIO(all_content)))
    assert all_parsed[1][5].startswith("'=")


def test_json_export_contains_only_journal_data_and_respects_user_isolation(client):
    settings.registration_enabled = True
    register(client, "first-analytics@example.com")
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    save_entry(client, today, 4, 3, "Private journal note")

    own = client.get("/api/v1/analytics/export?format=json")
    assert own.status_code == 200
    payload = json.loads(own.text)
    assert payload["schema_version"] == 1
    assert payload["entries_count"] == 1
    assert payload["timezone"] == "UTC"
    assert payload["entries"][0]["comment"] == "Private journal note"
    assert "email" not in own.text

    client.cookies.clear()
    register(client, "second-analytics@example.com", allow_additional=True)
    other = client.get("/api/v1/analytics/export?format=json")
    assert other.status_code == 200
    assert json.loads(other.text)["entries"] == []


def test_export_rejects_reversed_period_and_unknown_format(client):
    register(client)
    today = date.fromisoformat(client.get("/api/v1/journal/today").json()["entry_date"])
    reversed_period = client.get(
        f"/api/v1/analytics/export?format=json&from={today.isoformat()}&to={(today - timedelta(days=1)).isoformat()}"
    )
    assert reversed_period.status_code == 422
    unknown_format = client.get("/api/v1/analytics/export?format=xlsx")
    assert unknown_format.status_code == 422


def test_empty_analytics_summary_has_null_averages_and_zero_distributions(client):
    register(client)
    response = client.get("/api/v1/analytics/summary?preset=30d")
    assert response.status_code == 200
    body = response.json()
    assert body["entries_count"] == 0
    assert body["mood_average"] is None
    assert body["physical_state_average"] is None
    assert [item["count"] for item in body["mood_distribution"]] == [0, 0, 0, 0]
    assert body["points"] == []
