import json
from pathlib import Path

import respx
from expense_agent.config import AppSettings
from expense_agent.main import create_app
from fastapi.testclient import TestClient
from httpx import Response


def test_compatible_assistant_sends_only_anonymized_aggregate_facts(tmp_path: Path) -> None:
    settings = AppSettings(
        data_dir=tmp_path,
        database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}",
        LLM_API_KEY="secret",
    )
    client = TestClient(create_app(settings))
    account = client.post("/api/accounts", json={"name": "Banco Privado", "type": "checking"}).json()
    database = client.app.state.database
    with database.session() as db:
        from expense_agent.infrastructure.db import Transaction

        db.add(
            Transaction(
                account_id=account["id"],
                date="2026-07-01",
                original_description="Netflix Chile 1234",
                normalized_description="NETFLIX CHILE 1234",
                merchant_key="NETFLIX CHILE 1234",
                amount_clp=12_000,
                direction="expense",
                confidence_bp=8500,
                source="dictionary",
                status="active",
                fingerprint="assistant-test",
            )
        )
        db.commit()
    client.put(
        "/api/settings",
        json={
            "locale": "es-CL",
            "currency": "CLP",
            "review_baseline_minutes": 30,
            "classification_threshold_bp": 8500,
            "provider_name": "compatible",
            "base_url": "http://localhost:9999/v1",
            "model": "free-model",
            "api_mode": "chat_completions",
        },
    )
    answer = {
        "answer_markdown": "El gasto aumentó en CLP 12.000.",
        "referenced_fact_ids": ["category-2026-07-1"],
        "suggested_actions": [],
        "disclaimer": None,
    }
    with respx.mock(base_url="http://localhost:9999/v1") as mock:
        route = mock.post("/chat/completions").mock(
            return_value=Response(
                200,
                json={"choices": [{"message": {"content": json.dumps(answer)}}]},
            )
        )
        response = client.post(
            "/api/assistant/query",
            json={"question": "¿Qué pasó con Banco Privado y Netflix Chile 1234?", "messages": []},
        )
    assert response.status_code == 200, response.text
    assert response.json()["referenced_fact_ids"] == ["category-2026-07-1"]
    sent = route.calls[0].request.content.decode()
    assert "Banco Privado" not in sent
    assert "Netflix Chile 1234" not in sent
    assert "original_description" not in sent
    assert "secret" not in sent
    assert "Cuenta-01" in sent
    assert "Comercio-01" in sent


def test_compatible_assistant_maps_rate_limit_without_leaking_payload(tmp_path: Path) -> None:
    settings = AppSettings(
        data_dir=tmp_path,
        database_url=f"sqlite:///{tmp_path / 'test.sqlite3'}",
        LLM_API_KEY="secret",
    )
    client = TestClient(create_app(settings))
    client.put(
        "/api/settings",
        json={
            "locale": "es-CL",
            "currency": "CLP",
            "review_baseline_minutes": 30,
            "classification_threshold_bp": 8500,
            "provider_name": "compatible",
            "base_url": "http://localhost:9999/v1",
            "model": "free-model",
            "api_mode": "chat_completions",
        },
    )
    with respx.mock(base_url="http://localhost:9999/v1") as mock:
        mock.post("/chat/completions").mock(return_value=Response(429, text="private provider body"))
        response = client.post("/api/assistant/query", json={"question": "Resumen", "messages": []})
    assert response.status_code == 503
    assert response.json()["code"] == "PROVIDER_RATE_LIMITED"
    assert "private provider body" not in response.text

