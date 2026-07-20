from io import BytesIO
from pathlib import Path

from expense_agent.config import AppSettings
from expense_agent.main import create_app
from fastapi.testclient import TestClient


def api(tmp_path: Path) -> TestClient:
    settings = AppSettings(data_dir=tmp_path, database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}")
    return TestClient(create_app(settings))


def import_rows(client: TestClient, account_id: str, rows: str) -> dict[str, object]:
    content = "Fecha;Descripcion;Monto\n" + rows
    preview = client.post(
        "/api/imports/validate",
        data={
            "account_id": account_id,
            "mapping_json": '{"date":"Fecha","description":"Descripcion","amount":"Monto"}',
            "date_format": "%d-%m-%Y",
        },
        files={"file": ("movimientos.csv", BytesIO(content.encode()), "text/csv")},
    )
    assert preview.status_code == 200, preview.text
    committed = client.post(f"/api/imports/{preview.json()['import_session_id']}/commit")
    assert committed.status_code == 200, committed.text
    return committed.json()


def test_versioned_accounts_categories_transactions_and_merge(tmp_path: Path) -> None:
    client = api(tmp_path)
    account = client.post("/api/accounts", json={"name": "Cuenta", "type": "checking"}).json()
    updated = client.patch(
        f"/api/accounts/{account['id']}",
        json={"name": "Cuenta diaria", "type": "checking", "active": True, "expected_version": 1},
    )
    assert updated.status_code == 200
    assert updated.json()["version"] == 2

    created_category = client.post("/api/categories", json={"name": "Cafeterias"})
    assert created_category.status_code == 201
    target = client.post("/api/categories", json={"name": "Comidas fuera"}).json()

    import_rows(client, account["id"], "01-07-2026;CAFE CENTRAL;-8000\n")
    transaction = client.get("/api/transactions?month=2026-07").json()["items"][0]
    reviewed = client.patch(
        f"/api/transactions/{transaction['id']}",
        json={
            "category_id": created_category.json()["id"],
            "expected_version": transaction["version"],
            "create_rule": True,
        },
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["source"] == "manual_review"

    merged = client.post(
        f"/api/categories/{created_category.json()['id']}/merge",
        json={"target_category_id": target["id"], "expected_version": 1, "confirm": True},
    )
    assert merged.status_code == 200
    assert merged.json()["moved_transactions"] == 1
    assert client.get("/api/transactions?month=2026-07").json()["items"][0]["category_id"] == target["id"]


def test_review_candidates_require_explicit_decisions(tmp_path: Path) -> None:
    client = api(tmp_path)
    first = client.post("/api/accounts", json={"name": "Banco", "type": "checking"}).json()
    second = client.post("/api/accounts", json={"name": "Ahorro", "type": "savings"}).json()
    import_rows(
        client,
        first["id"],
        "01-07-2026;CAFE;-10000\n03-07-2026;CAFE;-10000\n04-07-2026;TRASPASO;-50000\n",
    )
    import_rows(client, second["id"], "05-07-2026;TRASPASO;50000\n")

    review = client.get("/api/review").json()
    assert review["transactions"]
    assert review["duplicate_candidates"]
    assert review["transfer_candidates"]

    duplicate = review["duplicate_candidates"][0]
    decided = client.post(
        f"/api/duplicates/{duplicate['id']}/decision",
        json={"decision": "confirm", "expected_version": duplicate["version"]},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "confirmed"

    transfer = review["transfer_candidates"][0]
    decided = client.post(
        f"/api/transfers/{transfer['id']}/decision",
        json={"decision": "confirm", "expected_version": transfer["version"]},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "confirmed"


def test_subscriptions_dashboard_comparison_and_metrics(tmp_path: Path) -> None:
    client = api(tmp_path)
    account = client.post("/api/accounts", json={"name": "Banco", "type": "checking"}).json()
    import_rows(
        client,
        account["id"],
        "01-05-2026;STREAM PLUS;-10000\n01-06-2026;STREAM PLUS;-10200\n01-07-2026;STREAM PLUS;-10100\n",
    )
    subscriptions = client.get("/api/subscriptions").json()
    assert len(subscriptions) == 1
    confirmed = client.post(
        f"/api/subscriptions/{subscriptions[0]['id']}/decision",
        json={"decision": "confirm", "expected_version": 1},
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "active"

    dashboard = client.get("/api/dashboard/2026-07?compare_to=2026-06")
    assert dashboard.status_code == 200
    assert dashboard.json()["comparison"]["total_delta_clp"] == -100
    assert dashboard.json()["data_through"] == "2026-07-01"

    review = client.post("/api/review-sessions").json()
    client.post(f"/api/review-sessions/{review['id']}/heartbeat")
    client.post(f"/api/review-sessions/{review['id']}/complete")
    metrics = client.get("/api/metrics").json()
    assert metrics["review_sessions"] == 1
    assert metrics["baseline_minutes"] == 30

