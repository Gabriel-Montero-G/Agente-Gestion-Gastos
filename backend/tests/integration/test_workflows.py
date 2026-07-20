from pathlib import Path

from expense_agent.config import AppSettings
from expense_agent.main import create_app
from fastapi.testclient import TestClient


def api(tmp_path: Path) -> TestClient:
    settings = AppSettings(data_dir=tmp_path, database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}")
    return TestClient(create_app(settings))


def test_categories_rules_actions_and_review_sessions(tmp_path: Path) -> None:
    client = api(tmp_path)
    categories = client.get("/api/categories").json()
    assert len(categories) >= 15

    rule = client.post(
        "/api/rules",
        json={"match_type": "contains", "match_value": "SUPERMERCADO", "category_id": categories[0]["id"]},
    )
    assert rule.status_code == 201

    action = client.post(
        "/api/actions",
        json={"type": "review_subscription", "title": "Revisar streaming", "reason_code": "UNUSED"},
    )
    assert action.status_code == 201
    updated = client.patch(
        f"/api/actions/{action.json()['id']}",
        json={"status": "snoozed", "expected_version": 1, "snoozed_until": "2026-08-01"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "snoozed"

    review = client.post("/api/review-sessions", json={})
    assert review.status_code == 201
    assert client.post(f"/api/review-sessions/{review.json()['id']}/heartbeat").status_code == 200
    complete = client.post(f"/api/review-sessions/{review.json()['id']}/complete")
    assert complete.status_code == 200
    assert complete.json()["completed"] is True


def test_assistant_degrades_when_provider_is_not_configured(tmp_path: Path) -> None:
    client = api(tmp_path)
    response = client.post("/api/assistant/query", json={"question": "¿Por qué gasté más?", "messages": []})
    assert response.status_code == 424
    assert response.json()["code"] == "PROVIDER_NOT_CONFIGURED"


def test_provider_test_never_accepts_a_key_in_payload(tmp_path: Path) -> None:
    client = api(tmp_path)
    response = client.post("/api/providers/test", json={"api_key": "must-not-be-accepted"})
    assert response.status_code == 422
    assert "must-not-be-accepted" not in response.text

