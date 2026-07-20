import json

import httpx
import pytest
from expense_agent.infrastructure.llm.gateway import (
    ProviderFailure,
    _map_http_status,
    _parse_answer,
    query_compatible,
)


def test_gateway_filters_unknown_fact_references_and_falls_back_to_text() -> None:
    answer = _parse_answer(
        json.dumps(
            {
                "answer_markdown": "Resumen",
                "referenced_fact_ids": ["known", "invented"],
                "suggested_actions": [],
                "disclaimer": None,
            }
        ),
        {"known"},
    )
    assert answer.referenced_fact_ids == ["known"]
    fallback = _parse_answer("respuesta libre", set())
    assert fallback.answer_markdown == "respuesta libre"
    assert fallback.suggested_actions == []


@pytest.mark.parametrize(
    ("status", "code", "mapped_status"),
    [(401, "PROVIDER_UNAUTHORIZED", 424), (429, "PROVIDER_RATE_LIMITED", 503), (500, "PROVIDER_UNAVAILABLE", 503)],
)
def test_provider_status_mapping(status: int, code: str, mapped_status: int) -> None:
    error = _map_http_status(status)
    assert (error.code, error.status_code) == (code, mapped_status)


def test_compatible_gateway_rejects_invalid_provider_schema(monkeypatch) -> None:
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: httpx.Response(200, json={"choices": []}))
    with pytest.raises(ProviderFailure, match="PROVIDER_SCHEMA_INVALID"):
        query_compatible(
            api_key="secret",
            base_url="https://provider.example/v1",
            model="model",
            context_json="{}",
            allowed_fact_ids=set(),
        )


def test_compatible_gateway_maps_network_errors(monkeypatch) -> None:
    def fail(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "post", fail)
    with pytest.raises(ProviderFailure, match="PROVIDER_TIMEOUT"):
        query_compatible(
            api_key="secret",
            base_url="https://provider.example/v1",
            model="model",
            context_json="{}",
            allowed_fact_ids=set(),
        )

