import pytest
from expense_agent.infrastructure.llm.anonymizer import PrivacyViolation, anonymize_context


def test_anonymizer_replaces_known_entities_and_keeps_allowlisted_facts() -> None:
    result = anonymize_context(
        question="¿Por qué gasté más en Banco Uno y Netflix?",
        facts=[{"id": "fact-1", "kind": "delta", "amount_clp": 5000, "period": "2026-07"}],
        accounts=["Banco Uno"],
        merchants=["Netflix"],
    )
    assert "Banco Uno" not in result.question
    assert "Netflix" not in result.question
    assert "Cuenta-01" in result.question
    assert "Comercio-01" in result.question
    assert result.facts[0].amount_clp == 5000


def test_privacy_guard_rejects_prohibited_fields() -> None:
    with pytest.raises(PrivacyViolation):
        anonymize_context(
            question="Resumen",
            facts=[{"id": "fact-1", "original_description": "raw bank text"}],
            accounts=[],
            merchants=[],
        )

