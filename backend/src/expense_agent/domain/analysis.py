from dataclasses import dataclass


@dataclass(frozen=True)
class BudgetSnapshot:
    spent_clp: int
    available_clp: int
    consumed_bp: int
    projected_clp: int | None
    alert: str | None
    stale: bool


@dataclass(frozen=True)
class Contribution:
    category: str
    delta_clp: int


@dataclass(frozen=True)
class PeriodComparison:
    total_delta_clp: int
    contributions: list[Contribution]


def budget_snapshot(
    amounts: list[tuple[int, str, str]],
    limit_clp: int,
    elapsed_days: int,
    days_in_month: int,
    data_age_days: int,
) -> BudgetSnapshot:
    spent = sum(
        amount
        for amount, direction, status in amounts
        if direction == "expense" and status == "active"
    )
    consumed_bp = round(spent * 10_000 / limit_clp) if limit_clp else 0
    stale = data_age_days >= 7
    projected = None
    if elapsed_days >= 7 and not stale:
        projected = round(spent / elapsed_days * days_in_month)
    alert = None
    if consumed_bp >= 10_000:
        alert = "exceeded"
    elif consumed_bp >= 8_000:
        alert = "warning"
    elif projected is not None and projected > limit_clp:
        alert = "projected_excess"
    return BudgetSnapshot(spent, limit_clp - spent, consumed_bp, projected, alert, stale)


def compare_periods(current: dict[str, int], previous: dict[str, int]) -> PeriodComparison:
    categories = set(current) | set(previous)
    contributions = [
        Contribution(category, current.get(category, 0) - previous.get(category, 0))
        for category in categories
    ]
    contributions.sort(key=lambda item: (-abs(item.delta_clp), item.category))
    return PeriodComparison(sum(current.values()) - sum(previous.values()), contributions)

