from collections import defaultdict
from datetime import date, datetime

from sqlalchemy.orm import Session

from expense_agent.domain.matching import (
    MatchableTransaction,
    possible_duplicates,
    transfer_candidates,
)
from expense_agent.domain.subscriptions import detect_subscription, is_price_increase
from expense_agent.infrastructure.db import (
    Alert,
    DuplicateCandidate,
    Subscription,
    Transaction,
    TransferCandidate,
)


def refresh_insights(db: Session) -> None:
    transactions = db.query(Transaction).all()
    matchable = [
        MatchableTransaction(
            id=item.id,
            account_id=item.account_id,
            date=date.fromisoformat(item.date),
            amount_clp=item.amount_clp,
            direction=item.direction,
            merchant_key=item.merchant_key,
        )
        for item in transactions
        if item.status in {"active", "pending_review"}
    ]

    existing_duplicates = {
        (item.transaction_a_id, item.transaction_b_id) for item in db.query(DuplicateCandidate)
    }
    for left_id, right_id in possible_duplicates(matchable):
        if (left_id, right_id) not in existing_duplicates:
            db.add(DuplicateCandidate(transaction_a_id=left_id, transaction_b_id=right_id))

    existing_transfers = {
        (item.debit_transaction_id, item.credit_transaction_id)
        for item in db.query(TransferCandidate)
    }
    for debit_id, credit_id in transfer_candidates(matchable):
        if (debit_id, credit_id) not in existing_transfers:
            db.add(
                TransferCandidate(
                    debit_transaction_id=debit_id,
                    credit_transaction_id=credit_id,
                )
            )

    charges: dict[str, list[tuple[date, int]]] = defaultdict(list)
    for item in transactions:
        if item.direction == "expense" and item.status not in {"confirmed_duplicate", "confirmed_transfer"}:
            charges[item.merchant_key].append((date.fromisoformat(item.date), item.amount_clp))
    for merchant, items in charges.items():
        candidate = detect_subscription(merchant, items)
        if candidate is None:
            continue
        subscription = (
            db.query(Subscription).filter(Subscription.merchant_key == merchant).one_or_none()
        )
        if subscription is None:
            db.add(
                Subscription(
                    merchant_key=merchant,
                    cadence=candidate.cadence,
                    expected_amount_clp=candidate.expected_amount_clp,
                )
            )
        elif subscription.status == "active":
            latest = max(items, key=lambda item: item[0])
            if is_price_increase(subscription.expected_amount_clp, latest[1]):
                exists = (
                    db.query(Alert)
                    .filter(
                        Alert.type == "subscription_increase",
                        Alert.entity_id == subscription.id,
                        Alert.status == "active",
                    )
                    .first()
                )
                if exists is None:
                    db.add(
                        Alert(
                            type="subscription_increase",
                            severity="warning",
                            entity_type="subscription",
                            entity_id=subscription.id,
                            period=datetime.now().strftime("%Y-%m"),
                        )
                    )

