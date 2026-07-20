from io import BytesIO
from pathlib import Path

from expense_agent.config import AppSettings
from expense_agent.main import create_app
from fastapi.testclient import TestClient


def api(tmp_path: Path) -> TestClient:
    settings = AppSettings(data_dir=tmp_path, database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}")
    return TestClient(create_app(settings))


def csv_file() -> BytesIO:
    return BytesIO(
        "Fecha;Descripción;Monto\n01-07-2026;SUPERMERCADO CENTRAL;-12500\n02-07-2026;SUELDO;850000\n".encode()
    )


def test_validate_commit_and_reimport_is_idempotent(tmp_path: Path) -> None:
    client = api(tmp_path)
    account = client.post("/api/accounts", json={"name": "Cuenta principal", "type": "checking"}).json()
    data = {
        "account_id": account["id"],
        "mapping_json": '{"date":"Fecha","description":"Descripción","amount":"Monto"}',
        "date_format": "%d-%m-%Y",
        "save_profile": "true",
    }
    preview = client.post(
        "/api/imports/validate",
        data=data,
        files={"file": ("movimientos.csv", csv_file(), "text/csv")},
    )
    assert preview.status_code == 200
    assert preview.json()["counts"] == {"valid": 2, "invalid": 0, "exact_duplicates": 0}

    committed = client.post(f"/api/imports/{preview.json()['import_session_id']}/commit")
    assert committed.status_code == 200
    assert committed.json()["imported"] == 2
    assert (tmp_path / "backup" / "last.sqlite3").exists()

    second_preview = client.post(
        "/api/imports/validate",
        data=data,
        files={"file": ("movimientos.csv", csv_file(), "text/csv")},
    )
    assert second_preview.json()["counts"]["exact_duplicates"] == 2
    second_commit = client.post(f"/api/imports/{second_preview.json()['import_session_id']}/commit")
    assert second_commit.json()["imported"] == 0
    assert second_commit.json()["excluded"] == 2


def test_invalid_file_returns_row_reasons(tmp_path: Path) -> None:
    client = api(tmp_path)
    account = client.post("/api/accounts", json={"name": "Cuenta", "type": "checking"}).json()
    response = client.post(
        "/api/imports/validate",
        data={
            "account_id": account["id"],
            "mapping_json": '{"date":"Fecha","description":"Descripción","amount":"Monto"}',
            "date_format": "%d-%m-%Y",
        },
        files={
            "file": (
                "bad.csv",
                BytesIO("Fecha;Descripción;Monto\nno-fecha;Tienda;abc\n".encode()),
                "text/csv",
            )
        },
    )
    assert response.status_code == 200
    assert response.json()["counts"]["invalid"] == 1
    assert response.json()["errors"][0]["source_row"] == 2

