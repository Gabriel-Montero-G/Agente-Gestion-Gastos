from dataclasses import dataclass
from datetime import date
from statistics import median


@dataclass(frozen=True)
class SubscriptionCandidate:
    merchant_key: str
    cadence: str
    expected_amount_clp: int


_WINDOWS = {
    "weekly": (5, 9),
    "monthly": (25, 35),
    "quarterly": (80, 100),
    "annual": (350, 380),
}


def detect_subscription(
    merchant_key: str, charges: list[tuple[date, int]]
) -> SubscriptionCandidate | None:
    if len(charges) < 3:
        return None
    ordered = sorted(charges)
    intervals = [
        (right[0] - left[0]).days for left, right in zip(ordered, ordered[1:], strict=False)
    ]
    interval_median = median(intervals)
    cadence = next(
        (name for name, (low, high) in _WINDOWS.items() if low <= interval_median <= high),
        None,
    )
    if cadence is None:
        return None
    expected = round(median(amount for _, amount in ordered))
    if any(abs(amount - expected) / expected > 0.10 for _, amount in ordered):
        return None
    return SubscriptionCandidate(merchant_key, cadence, expected)


def is_price_increase(expected_clp: int, new_clp: int) -> bool:
    return new_clp > expected_clp * 1.05 and new_clp - expected_clp >= 500
