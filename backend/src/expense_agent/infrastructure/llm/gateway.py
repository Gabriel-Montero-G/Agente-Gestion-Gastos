import json
from typing import Any

import httpx
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ProviderFailure(RuntimeError):
    def __init__(self, code: str, status_code: int = 503) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code


class AssistantAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_markdown: str
    referenced_fact_ids: list[str] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)
    disclaimer: str | None = None


_SYSTEM = """Eres un asistente de gastos personales. Explica únicamente los hechos JSON entregados.
No inventes cifras, no des asesoría financiera regulada y no indiques que ejecutaste pagos o
cancelaciones. Devuelve JSON con answer_markdown, referenced_fact_ids, suggested_actions y
disclaimer. Las acciones son recomendaciones de revisión, nunca operaciones externas."""


_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "answer_markdown": {"type": "string"},
        "referenced_fact_ids": {"type": "array", "items": {"type": "string"}},
        "suggested_actions": {"type": "array", "items": {"type": "string"}},
        "disclaimer": {"type": ["string", "null"]},
    },
    "required": ["answer_markdown", "referenced_fact_ids", "suggested_actions", "disclaimer"],
}


def _parse_answer(raw: str, allowed_fact_ids: set[str]) -> AssistantAnswer:
    try:
        answer = AssistantAnswer.model_validate(json.loads(raw))
    except (json.JSONDecodeError, ValidationError):
        return AssistantAnswer(
            answer_markdown=raw.strip() or "El proveedor no entregó una respuesta utilizable."
        )
    answer.referenced_fact_ids = [
        item for item in answer.referenced_fact_ids if item in allowed_fact_ids
    ]
    return answer


def _map_http_status(status_code: int) -> ProviderFailure:
    if status_code == 401:
        return ProviderFailure("PROVIDER_UNAUTHORIZED", 424)
    if status_code == 429:
        return ProviderFailure("PROVIDER_RATE_LIMITED")
    return ProviderFailure("PROVIDER_UNAVAILABLE")


def query_compatible(
    *, api_key: str, base_url: str, model: str, context_json: str, allowed_fact_ids: set[str]
) -> AssistantAnswer:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": context_json},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "expense_explanation", "strict": True, "schema": _SCHEMA},
        },
    }
    try:
        response = httpx.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=30,
        )
    except (httpx.TimeoutException, httpx.NetworkError) as exc:
        raise ProviderFailure("PROVIDER_TIMEOUT") from exc
    if response.status_code >= 400:
        raise _map_http_status(response.status_code)
    try:
        raw = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ProviderFailure("PROVIDER_SCHEMA_INVALID") from exc
    return _parse_answer(str(raw), allowed_fact_ids)


def query_openai(
    *, api_key: str, base_url: str, model: str, context_json: str, allowed_fact_ids: set[str]
) -> AssistantAnswer:
    try:
        response = OpenAI(api_key=api_key, base_url=base_url, timeout=30).responses.create(
            model=model,
            instructions=_SYSTEM,
            input=context_json,
            store=False,
            text={
                "format": {
                    "type": "json_schema",
                    "name": "expense_explanation",
                    "strict": True,
                    "schema": _SCHEMA,
                }
            },
        )
    except APIStatusError as exc:
        raise _map_http_status(exc.status_code) from exc
    except (APIConnectionError, APITimeoutError) as exc:
        raise ProviderFailure("PROVIDER_TIMEOUT") from exc
    return _parse_answer(response.output_text, allowed_fact_ids)

