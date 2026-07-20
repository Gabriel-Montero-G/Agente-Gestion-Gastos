from datetime import date
from decimal import Decimal

import pytest
from expense_agent.domain.analysis import budget_snapshot
from expense_agent.domain.classification import classify
from expense_agent.domain.normalization import merchant_key, parse_amount
from expense_agent.domain.subscriptions import detect_subscription, is_price_increase


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("COMPRA CAFETERIA", "CAFETERIA"),
        ("PAGO SERVICIO", "SERVICIO"),
        ("POS TIENDA", "TIENDA"),
        ("WEBPAY COMERCIO", "COMERCIO"),
        ("TRANSACCION BANCO", "BANCO"),
        ("OTRO TEXTO", "OTRO TEXTO"),
    ],
)
def test_merchant_normalization_removes_only_known_prefix(raw: str, expected: str) -> None:
    assert merchant_key(raw) == expected


@pytest.mark.parametrize("raw", [True, "", "abc", "12,50", Decimal("NaN")])
def test_invalid_clp_amounts_are_rejected(raw: object) -> None:
    with pytest.raises(ValueError):
        parse_amount(raw)  # type: ignore[arg-type]


def test_classification_uses_corrections_dictionary_and_manual_fallback() -> None:
    corrected = classify("CAFE", {}, {"CAFE": ["Comidas", "Comidas"]}, {})
    assert (corrected.category, corrected.confidence_bp, corrected.source) == (
        "Comidas",
        9500,
        "merchant_history",
    )
    dictionary = classify("METRO CENTRAL", {}, {}, {"METRO": "Transporte"})
    assert (dictionary.category, dictionary.confidence_bp, dictionary.source) == (
        "Transporte",
        8500,
        "dictionary",
    )
    fallback = classify("DESCONOCIDO", {}, {}, {})
    assert fallback.category is None
    assert fallback.source == "manual_review"


def test_budget_alert_boundaries_and_stale_projection() -> None:
    warning = budget_snapshot([(800, "expense", "active")], 1000, 8, 30, 0)
    assert warning.alert == "warning"
    exceeded = budget_snapshot([(1000, "expense", "active")], 1000, 8, 30, 0)
    assert exceeded.alert == "exceeded"
    stale = budget_snapshot([(500, "expense", "active")], 1000, 10, 30, 7)
    assert stale.stale is True
    assert stale.projected_clp is None


def test_subscription_rejects_irregular_cadence_and_exact_five_percent() -> None:
    assert (
        detect_subscription(
            "CAFE",
            [
                (date(2026, 1, 1), 1000),
                (date(2026, 1, 15), 1000),
                (date(2026, 1, 29), 1000),
            ],
        )
        is None
    )
    assert is_price_increase(10_000, 10_500) is False
