from datetime import date

from expense_agent.domain.analysis import budget_snapshot, compare_periods
from expense_agent.domain.classification import classify
from expense_agent.domain.matching import (
    MatchableTransaction,
    possible_duplicates,
    transfer_candidates,
)
from expense_agent.domain.models import TransactionInput
from expense_agent.domain.normalization import fingerprint, normalize_description, parse_amount
from expense_agent.domain.subscriptions import detect_subscription, is_price_increase


def tx(day: int, amount: int, merchant: str = "STREAM") -> TransactionInput:
    return TransactionInput(
        account_id="account-1",
        date=date(2026, 7, day),
        original_description=merchant,
        amount_clp=amount,
        direction="expense",
    )


def test_normalization_and_fingerprint_are_deterministic() -> None:
    assert normalize_description("  Pago\tSuper  Mercado  ") == "PAGO SUPER MERCADO"
    first = fingerprint(tx(1, 12500, "Pago tienda"))
    second = fingerprint(tx(1, 12500, "  Pago   tienda "))
    assert first == second


def test_parse_amount_supports_chilean_formats() -> None:
    assert parse_amount("$ 1.234.567") == 1_234_567
    assert parse_amount("1.234,00") == 1_234
    assert parse_amount("-12.500") == -12_500


def test_classification_obeys_precedence() -> None:
    decision = classify(
        merchant_key="SUPERMERCADO CENTRAL",
        user_rules={"SUPERMERCADO": "Alimentación"},
        correction_history={"SUPERMERCADO CENTRAL": ["Otros", "Otros"]},
        dictionary={"SUPERMERCADO": "Compras personales"},
    )
    assert decision.category == "Alimentación"
    assert decision.confidence_bp == 10_000
    assert decision.source == "user_rule"


def test_budget_excludes_income_and_confirmed_transfers() -> None:
    snapshot = budget_snapshot(
        amounts=[
            (10_000, "expense", "active"),
            (3_000, "income", "active"),
            (5_000, "expense", "confirmed_transfer"),
        ],
        limit_clp=20_000,
        elapsed_days=10,
        days_in_month=31,
        data_age_days=2,
    )
    assert snapshot.spent_clp == 10_000
    assert snapshot.available_clp == 10_000
    assert snapshot.consumed_bp == 5_000
    assert snapshot.projected_clp == 31_000


def test_period_comparison_orders_absolute_contribution() -> None:
    result = compare_periods(
        current={"Alimentación": 120_000, "Transporte": 30_000},
        previous={"Alimentación": 80_000, "Transporte": 70_000},
    )
    assert result.total_delta_clp == 0
    assert [item.category for item in result.contributions] == ["Alimentación", "Transporte"]


def test_subscription_requires_three_compatible_charges() -> None:
    candidate = detect_subscription(
        merchant_key="STREAM",
        charges=[
            (date(2026, 4, 1), 10_000),
            (date(2026, 5, 1), 10_500),
            (date(2026, 6, 1), 10_200),
        ],
    )
    assert candidate is not None
    assert candidate.cadence == "monthly"
    assert candidate.expected_amount_clp == 10_200


def test_subscription_rejects_amounts_outside_tolerance() -> None:
    assert (
        detect_subscription(
            merchant_key="STREAM",
            charges=[
                (date(2026, 4, 1), 10_000),
                (date(2026, 5, 1), 15_000),
                (date(2026, 6, 1), 10_000),
            ],
        )
        is None
    )


def test_subscription_increase_requires_both_thresholds() -> None:
    assert not is_price_increase(10_000, 10_500)
    assert not is_price_increase(5_000, 5_499)
    assert is_price_increase(10_000, 10_600)


def test_possible_duplicate_and_transfer_windows() -> None:
    items = [
        MatchableTransaction("a", "account-1", date(2026, 7, 1), 10_000, "expense", "TIENDA"),
        MatchableTransaction("b", "account-1", date(2026, 7, 3), 10_000, "expense", "TIENDA"),
        MatchableTransaction("c", "account-2", date(2026, 7, 2), 10_000, "income", "TRASPASO"),
    ]
    assert possible_duplicates(items) == [("a", "b")]
    assert transfer_candidates(items) == [("a", "c"), ("b", "c")]
