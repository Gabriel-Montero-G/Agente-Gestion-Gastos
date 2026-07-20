import json
import re
from typing import Any

from pydantic import BaseModel, ConfigDict


class PrivacyViolation(ValueError):
    pass


class FinancialFact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    kind: str | None = None
    label: str | None = None
    amount_clp: int | None = None
    period: str | None = None


class AnonymizedContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    facts: list[FinancialFact]


_PROHIBITED = {
    "original_description",
    "account_name",
    "merchant_name",
    "filename",
    "api_key",
}


def _replace_entities(text: str, values: list[str], prefix: str) -> str:
    result = text
    for index, value in enumerate(sorted(set(values), key=str.casefold), start=1):
        result = re.sub(re.escape(value), f"{prefix}-{index:02d}", result, flags=re.IGNORECASE)
    return result


def anonymize_context(
    question: str,
    facts: list[dict[str, Any]],
    accounts: list[str],
    merchants: list[str],
) -> AnonymizedContext:
    serialized = json.dumps(facts, ensure_ascii=False).lower()
    if any(f'"{field.lower()}"' in serialized for field in _PROHIBITED):
        raise PrivacyViolation("assistant payload contains a prohibited field")
    sanitized = _replace_entities(question, accounts, "Cuenta")
    sanitized = _replace_entities(sanitized, merchants, "Comercio")
    return AnonymizedContext(question=sanitized, facts=[FinancialFact.model_validate(f) for f in facts])

