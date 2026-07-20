from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class MatchableTransaction:
    id: str
    account_id: str
    date: date
    amount_clp: int
    direction: str
    merchant_key: str


def possible_duplicates(items: list[MatchableTransaction]) -> list[tuple[str, str]]:
    matches: list[tuple[str, str]] = []
    ordered = sorted(items, key=lambda item: (item.date, item.id))
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            if (right.date - left.date).days > 2:
                break
            if (
                left.account_id == right.account_id
                and left.direction == right.direction
                and left.amount_clp == right.amount_clp
                and left.merchant_key == right.merchant_key
            ):
                matches.append((min(left.id, right.id), max(left.id, right.id)))
    return sorted(set(matches))


def transfer_candidates(items: list[MatchableTransaction]) -> list[tuple[str, str]]:
    matches: list[tuple[str, str]] = []
    ordered = sorted(items, key=lambda item: (item.date, item.id))
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            if (right.date - left.date).days > 3:
                break
            if (
                left.account_id != right.account_id
                and left.direction != right.direction
                and left.amount_clp == right.amount_clp
            ):
                debit = left if left.direction == "expense" else right
                credit = right if left.direction == "expense" else left
                matches.append((debit.id, credit.id))
    return sorted(set(matches))
