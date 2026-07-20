from pathlib import Path

from expense_agent.config import AppSettings
from expense_agent.main import create_app
from fastapi.testclient import TestClient


def client(tmp_path: Path) -> TestClient:
    settings = AppSettings(data_dir=tmp_path, database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}")
    return TestClient(create_app(settings))


def test_health_reports_schema_and_app_version(tmp_path: Path) -> None:
    response = client(tmp_path).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0", "schema_version": "1"}


def test_settings_never_return_api_key(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "secret-value")
    response = client(tmp_path).get("/api/settings")
    assert response.status_code == 200
    assert "api_key" not in response.json()
    assert "secret-value" not in response.text


def test_account_names_are_unique_case_insensitively(tmp_path: Path) -> None:
    api = client(tmp_path)
    assert api.post("/api/accounts", json={"name": "Banco Uno", "type": "checking"}).status_code == 201
    response = api.post("/api/accounts", json={"name": "banco uno", "type": "checking"})
    assert response.status_code == 409
    assert response.json()["code"] == "ACCOUNT_NAME_EXISTS"


def test_budget_dashboard_is_deterministic(tmp_path: Path) -> None:
    api = client(tmp_path)
    budget = api.put(
        "/api/budgets/2026-07",
        json={"total_limit_clp": 500_000, "category_limits": []},
    )
    assert budget.status_code == 200
    dashboard = api.get("/api/dashboard/2026-07")
    assert dashboard.status_code == 200
    assert dashboard.json()["budget"]["total_limit_clp"] == 500_000
    assert dashboard.json()["spent_clp"] == 0


def test_local_security_rejects_cross_site_requests_and_adds_request_id(tmp_path: Path) -> None:
    api = client(tmp_path)
    rejected_host = api.get("/api/health", headers={"host": "attacker.example"})
    assert rejected_host.status_code == 400
    assert rejected_host.json()["code"] == "HOST_NOT_ALLOWED"

    rejected_origin = api.get(
        "/api/health",
        headers={"host": "127.0.0.1:8765", "origin": "https://attacker.example"},
    )
    assert rejected_origin.status_code == 403
    assert rejected_origin.json()["code"] == "ORIGIN_NOT_ALLOWED"

    accepted = api.get(
        "/api/health",
        headers={"host": "127.0.0.1:8765", "origin": "http://127.0.0.1:8765"},
    )
    assert accepted.status_code == 200
    assert accepted.headers["x-request-id"]
    assert accepted.headers["x-content-type-options"] == "nosniff"
