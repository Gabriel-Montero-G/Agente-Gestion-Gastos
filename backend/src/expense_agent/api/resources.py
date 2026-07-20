from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from expense_agent.api.schemas import (
    AccountUpdate,
    CandidateDecision,
    CategoryCreate,
    CategoryMerge,
    CategoryUpdate,
    SubscriptionDecision,
    TransactionUpdate,
)
from expense_agent.infrastructure.db import (
    Account,
    ActionItem,
    Category,
    CategoryBudget,
    ClassificationEvent,
    ClassificationRule,
    Database,
    DuplicateCandidate,
    ReviewSession,
    SettingsRecord,
    Subscription,
    Transaction,
    TransferCandidate,
)

router = APIRouter(prefix="/api")


def database(request: Request) -> Database:
    return cast(Database, request.app.state.database)


def session(db: Database = Depends(database)) -> Iterator[Session]:
    with db.session() as current:
        yield current


def account_payload(item: Account) -> dict[str, object]:
    return {"id": item.id, "name": item.name, "type": item.type, "active": item.active, "version": item.version}


def transaction_payload(item: Transaction) -> dict[str, object]:
    return {
        "id": item.id,
        "account_id": item.account_id,
        "date": item.date,
        "description": item.original_description,
        "merchant_key": item.merchant_key,
        "amount_clp": item.amount_clp,
        "direction": item.direction,
        "category_id": item.category_id,
        "confidence_bp": item.confidence_bp,
        "source": item.source,
        "status": item.status,
        "version": item.version,
    }


@router.patch("/accounts/{account_id}")
def update_account(account_id: str, payload: AccountUpdate, db: Session = Depends(session)) -> dict[str, object]:
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(404, "ACCOUNT_NOT_FOUND")
    if account.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    account.name = payload.name.strip()
    account.type = payload.type
    account.active = payload.active
    account.version += 1
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "ACCOUNT_NAME_EXISTS") from exc
    return account_payload(account)


@router.post("/categories", status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(session)) -> dict[str, object]:
    item = Category(name=payload.name.strip())
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "CATEGORY_NAME_EXISTS") from exc
    return {"id": item.id, "name": item.name, "active": item.active, "version": item.version}


@router.patch("/categories/{category_id}")
def update_category(category_id: str, payload: CategoryUpdate, db: Session = Depends(session)) -> dict[str, object]:
    item = db.get(Category, category_id)
    if item is None:
        raise HTTPException(404, "CATEGORY_NOT_FOUND")
    if item.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    item.name = payload.name.strip()
    item.active = payload.active
    item.version += 1
    db.commit()
    return {"id": item.id, "name": item.name, "active": item.active, "version": item.version}


@router.post("/categories/{category_id}/merge")
def merge_category(category_id: str, payload: CategoryMerge, db: Session = Depends(session)) -> dict[str, object]:
    source = db.get(Category, category_id)
    target = db.get(Category, payload.target_category_id)
    if source is None or target is None or source.id == target.id:
        raise HTTPException(422, "CATEGORY_MERGE_INVALID")
    if source.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    if not payload.confirm:
        raise HTTPException(409, "CONFIRMATION_REQUIRED")
    moved = db.query(Transaction).filter(Transaction.category_id == source.id).update(
        {Transaction.category_id: target.id}, synchronize_session=False
    )
    db.query(ClassificationRule).filter(ClassificationRule.category_id == source.id).update(
        {ClassificationRule.category_id: target.id}, synchronize_session=False
    )
    for source_limit in db.query(CategoryBudget).filter(CategoryBudget.category_id == source.id).all():
        target_limit = db.get(CategoryBudget, (source_limit.budget_id, target.id))
        if target_limit:
            target_limit.limit_clp += source_limit.limit_clp
            db.delete(source_limit)
        else:
            source_limit.category_id = target.id
    source.active = False
    source.merged_into_id = target.id
    source.version += 1
    db.commit()
    return {"id": source.id, "merged_into_id": target.id, "moved_transactions": moved, "version": source.version}


@router.get("/transactions")
def list_transactions(
    month: str | None = None,
    account_id: str | None = None,
    transaction_status: str | None = Query(default=None, alias="status"),
    q: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(session),
) -> dict[str, object]:
    query = db.query(Transaction)
    if month:
        query = query.filter(Transaction.date.startswith(month))
    if account_id:
        query = query.filter(Transaction.account_id == account_id)
    if transaction_status:
        query = query.filter(Transaction.status == transaction_status)
    if q:
        query = query.filter(Transaction.normalized_description.contains(q.strip().upper()))
    total = query.count()
    items = query.order_by(Transaction.date.desc(), Transaction.id).offset(offset).limit(limit).all()
    return {"items": [transaction_payload(item) for item in items], "total": total, "limit": limit, "offset": offset}


@router.patch("/transactions/{transaction_id}")
def review_transaction(transaction_id: str, payload: TransactionUpdate, db: Session = Depends(session)) -> dict[str, object]:
    item = db.get(Transaction, transaction_id)
    category = db.get(Category, payload.category_id)
    if item is None:
        raise HTTPException(404, "TRANSACTION_NOT_FOUND")
    if category is None or not category.active:
        raise HTTPException(422, "CATEGORY_NOT_FOUND")
    if item.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    previous = item.category_id
    item.category_id = category.id
    item.confidence_bp = 10_000
    item.source = "manual_review"
    item.status = "active"
    item.version += 1
    db.add(
        ClassificationEvent(
            transaction_id=item.id,
            previous_category_id=previous,
            category_id=category.id,
            source="manual_review",
            confidence_bp=10_000,
        )
    )
    if payload.create_rule:
        exists = db.query(ClassificationRule).filter(
            ClassificationRule.match_type == "equals",
            ClassificationRule.match_value == item.merchant_key,
        ).one_or_none()
        if exists is None:
            db.add(ClassificationRule(match_type="equals", match_value=item.merchant_key, category_id=category.id, priority=10))
    db.commit()
    return transaction_payload(item)


def duplicate_payload(item: DuplicateCandidate) -> dict[str, object]:
    return {"id": item.id, "transaction_a_id": item.transaction_a_id, "transaction_b_id": item.transaction_b_id, "status": item.status, "version": item.version}


def transfer_payload(item: TransferCandidate) -> dict[str, object]:
    return {"id": item.id, "debit_transaction_id": item.debit_transaction_id, "credit_transaction_id": item.credit_transaction_id, "status": item.status, "version": item.version}


@router.get("/review")
def review_queue(db: Session = Depends(session)) -> dict[str, object]:
    transactions = db.query(Transaction).filter(Transaction.status == "pending_review").order_by(Transaction.date).all()
    duplicates = db.query(DuplicateCandidate).filter(DuplicateCandidate.status == "pending").all()
    transfers = db.query(TransferCandidate).filter(TransferCandidate.status == "pending").all()
    subscriptions = db.query(Subscription).filter(Subscription.status == "candidate").all()
    return {
        "transactions": [transaction_payload(item) for item in transactions],
        "duplicate_candidates": [duplicate_payload(item) for item in duplicates],
        "transfer_candidates": [transfer_payload(item) for item in transfers],
        "subscription_candidates": [subscription_payload(item) for item in subscriptions],
    }


@router.post("/duplicates/{candidate_id}/decision")
def decide_duplicate(candidate_id: str, payload: CandidateDecision, db: Session = Depends(session)) -> dict[str, object]:
    item = db.get(DuplicateCandidate, candidate_id)
    if item is None:
        raise HTTPException(404, "DUPLICATE_CANDIDATE_NOT_FOUND")
    if item.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    item.status = "confirmed" if payload.decision == "confirm" else "discarded"
    item.version += 1
    if payload.decision == "confirm":
        transaction = db.get(Transaction, item.transaction_b_id)
        if transaction is None:
            raise HTTPException(409, "CANDIDATE_TRANSACTION_MISSING")
        transaction.status = "confirmed_duplicate"
        transaction.version += 1
    db.commit()
    return duplicate_payload(item)


@router.post("/transfers/{candidate_id}/decision")
def decide_transfer(candidate_id: str, payload: CandidateDecision, db: Session = Depends(session)) -> dict[str, object]:
    item = db.get(TransferCandidate, candidate_id)
    if item is None:
        raise HTTPException(404, "TRANSFER_CANDIDATE_NOT_FOUND")
    if item.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    item.status = "confirmed" if payload.decision == "confirm" else "discarded"
    item.version += 1
    if payload.decision == "confirm":
        for transaction_id in (item.debit_transaction_id, item.credit_transaction_id):
            transaction = db.get(Transaction, transaction_id)
            if transaction is None:
                raise HTTPException(409, "CANDIDATE_TRANSACTION_MISSING")
            transaction.status = "confirmed_transfer"
            transaction.version += 1
    db.commit()
    return transfer_payload(item)


def subscription_payload(item: Subscription) -> dict[str, object]:
    return {
        "id": item.id,
        "merchant_key": item.merchant_key,
        "cadence": item.cadence,
        "expected_amount_clp": item.expected_amount_clp,
        "status": item.status,
        "last_reviewed_at": item.last_reviewed_at,
        "next_review_at": item.next_review_at,
        "version": item.version,
    }


@router.get("/subscriptions")
def list_subscriptions(db: Session = Depends(session)) -> list[dict[str, object]]:
    return [subscription_payload(item) for item in db.query(Subscription).order_by(Subscription.merchant_key).all()]


@router.post("/subscriptions/{subscription_id}/decision")
def decide_subscription(subscription_id: str, payload: SubscriptionDecision, db: Session = Depends(session)) -> dict[str, object]:
    item = db.get(Subscription, subscription_id)
    if item is None:
        raise HTTPException(404, "SUBSCRIPTION_NOT_FOUND")
    if item.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    now = datetime.now(UTC)
    if payload.decision in {"confirm", "used"}:
        item.status = "active"
        item.last_reviewed_at = now.isoformat()
        item.next_review_at = (now + timedelta(days=90)).isoformat()
    elif payload.decision == "unused":
        item.status = "unused"
        db.add(ActionItem(type="review_subscription", title=f"Revisar {item.merchant_key}", reason_code="UNUSED_SUBSCRIPTION", saving_type="recurring", saving_amount_clp=item.expected_amount_clp, entity_type="subscription", entity_id=item.id))
    elif payload.decision == "snooze":
        item.next_review_at = (now + timedelta(days=30)).isoformat()
    else:
        item.status = "dismissed"
    item.version += 1
    db.commit()
    return subscription_payload(item)


@router.get("/metrics")
def metrics(db: Session = Depends(session)) -> dict[str, object]:
    settings = db.get(SettingsRecord, 1)
    if settings is None:
        raise HTTPException(500, "SETTINGS_NOT_INITIALIZED")
    reviews = db.query(ReviewSession).filter(ReviewSession.completed.is_(True)).all()
    active_seconds = sum(item.active_seconds for item in reviews)
    baseline_seconds = len(reviews) * settings.review_baseline_minutes * 60
    recurring = sum(item.saving_amount_clp or 0 for item in db.query(ActionItem).filter(ActionItem.status == "pending", ActionItem.saving_type == "recurring").all())
    one_time = sum(item.saving_amount_clp or 0 for item in db.query(ActionItem).filter(ActionItem.status == "pending", ActionItem.saving_type == "one_time").all())
    return {
        "review_sessions": len(reviews),
        "baseline_minutes": settings.review_baseline_minutes,
        "active_seconds": active_seconds,
        "time_saved_seconds": max(baseline_seconds - active_seconds, 0),
        "recurring_monthly_savings_clp": recurring,
        "recurring_annual_savings_clp": recurring * 12,
        "one_time_savings_clp": one_time,
    }
