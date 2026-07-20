import calendar
import json
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import cast

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from expense_agent.api.schemas import (
    AccountCreate,
    AccountResponse,
    ActionCreate,
    ActionUpdate,
    AssistantQuery,
    BudgetUpdate,
    ProviderTestRequest,
    RuleCreate,
    SettingsUpdate,
)
from expense_agent.application.assistant_service import answer_question
from expense_agent.application.import_service import ImportService, ImportValidationError
from expense_agent.domain.analysis import budget_snapshot, compare_periods
from expense_agent.infrastructure.db import (
    Account,
    ActionItem,
    Budget,
    Category,
    CategoryBudget,
    ClassificationRule,
    Database,
    ReviewSession,
    SettingsRecord,
    Transaction,
)
from expense_agent.infrastructure.llm.gateway import ProviderFailure

router = APIRouter(prefix="/api")


def database(request: Request) -> Database:
    return cast(Database, request.app.state.database)


def session(db: Database = Depends(database)) -> Iterator[Session]:
    with db.session() as current:
        yield current


@router.get("/health")
def health(request: Request) -> dict[str, str]:
    settings = request.app.state.settings
    return {"status": "ok", "version": settings.version, "schema_version": settings.schema_version}


def settings_payload(record: SettingsRecord) -> dict[str, object]:
    return {
        "locale": record.locale,
        "currency": record.currency,
        "review_baseline_minutes": record.review_baseline_minutes,
        "classification_threshold_bp": record.classification_threshold_bp,
        "provider_name": record.provider_name,
        "base_url": record.base_url,
        "model": record.model,
        "api_mode": record.api_mode,
        "version": record.version,
    }


@router.get("/settings")
def get_settings(db: Session = Depends(session)) -> dict[str, object]:
    record = db.get(SettingsRecord, 1)
    if record is None:
        raise HTTPException(500, "SETTINGS_NOT_INITIALIZED")
    return settings_payload(record)


@router.put("/settings")
def put_settings(payload: SettingsUpdate, db: Session = Depends(session)) -> dict[str, object]:
    record = db.get(SettingsRecord, 1)
    if record is None:
        raise HTTPException(500, "SETTINGS_NOT_INITIALIZED")
    for key, value in payload.model_dump().items():
        setattr(record, key, value)
    record.version += 1
    db.commit()
    return settings_payload(record)


@router.get("/accounts", response_model=list[AccountResponse])
def list_accounts(db: Session = Depends(session)) -> list[Account]:
    return list(db.query(Account).order_by(Account.name).all())


@router.post("/accounts", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate, db: Session = Depends(session)) -> Account:
    account = Account(name=payload.name.strip(), type=payload.type)
    db.add(account)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="ACCOUNT_NAME_EXISTS") from exc
    db.refresh(account)
    return account


@router.put("/budgets/{month}")
def put_budget(month: str, payload: BudgetUpdate, db: Session = Depends(session)) -> dict[str, object]:
    budget = db.query(Budget).filter(Budget.month == month).one_or_none()
    if budget is None:
        budget = Budget(month=month, total_limit_clp=payload.total_limit_clp)
        db.add(budget)
        db.flush()
    else:
        budget.total_limit_clp = payload.total_limit_clp
        budget.version += 1
        db.query(CategoryBudget).filter(CategoryBudget.budget_id == budget.id).delete()
    db.add_all(
        CategoryBudget(
            budget_id=budget.id, category_id=item.category_id, limit_clp=item.limit_clp
        )
        for item in payload.category_limits
    )
    db.commit()
    return {
        "id": budget.id,
        "month": budget.month,
        "total_limit_clp": budget.total_limit_clp,
        "category_limits": [item.model_dump() for item in payload.category_limits],
        "version": budget.version,
    }


@router.get("/dashboard/{month}")
def dashboard(
    month: str, compare_to: str | None = None, db: Session = Depends(session)
) -> dict[str, object]:
    budget = db.query(Budget).filter(Budget.month == month).one_or_none()
    rows = db.query(Transaction).filter(Transaction.date.startswith(month)).all()
    today = date.today()
    snapshot = budget_snapshot(
        [(row.amount_clp, row.direction, row.status) for row in rows],
        budget.total_limit_clp if budget else 0,
        today.day if today.strftime("%Y-%m") == month else calendar.monthrange(*map(int, month.split("-")))[1],
        calendar.monthrange(*map(int, month.split("-")))[1],
        0,
    )
    current_by_category: dict[str, int] = {}
    for row in rows:
        if row.direction != "expense" or row.status != "active":
            continue
        category = db.get(Category, row.category_id) if row.category_id else None
        name = category.name if category else "Sin categoría"
        current_by_category[name] = current_by_category.get(name, 0) + row.amount_clp
    comparison_payload = None
    if compare_to:
        previous_by_category: dict[str, int] = {}
        previous_rows = db.query(Transaction).filter(Transaction.date.startswith(compare_to)).all()
        for row in previous_rows:
            if row.direction != "expense" or row.status != "active":
                continue
            category = db.get(Category, row.category_id) if row.category_id else None
            name = category.name if category else "Sin categoría"
            previous_by_category[name] = previous_by_category.get(name, 0) + row.amount_clp
        comparison = compare_periods(current_by_category, previous_by_category)
        comparison_payload = {
            "month": compare_to,
            "total_delta_clp": comparison.total_delta_clp,
            "contributions": [
                {"category": item.category, "delta_clp": item.delta_clp}
                for item in comparison.contributions
            ],
        }
    return {
        "month": month,
        "spent_clp": snapshot.spent_clp,
        "income_clp": sum(row.amount_clp for row in rows if row.direction == "income"),
        "available_clp": snapshot.available_clp,
        "consumed_bp": snapshot.consumed_bp,
        "projected_clp": snapshot.projected_clp,
        "alert": snapshot.alert,
        "stale": snapshot.stale,
        "data_through": max((row.date for row in rows), default=None),
        "categories": [
            {"category": category, "spent_clp": amount}
            for category, amount in sorted(current_by_category.items(), key=lambda item: -item[1])
        ],
        "comparison": comparison_payload,
        "budget": {
            "total_limit_clp": budget.total_limit_clp if budget else 0,
            "version": budget.version if budget else 0,
        },
    }


@router.get("/categories")
def list_categories(db: Session = Depends(session)) -> list[dict[str, object]]:
    return [
        {"id": item.id, "name": item.name, "active": item.active, "version": item.version}
        for item in db.query(Category).filter(Category.active.is_(True)).order_by(Category.name).all()
    ]


@router.post("/rules", status_code=201)
def create_rule(payload: RuleCreate, db: Session = Depends(session)) -> dict[str, object]:
    if db.get(Category, payload.category_id) is None:
        raise HTTPException(422, "CATEGORY_NOT_FOUND")
    rule = ClassificationRule(**payload.model_dump(), priority=100)
    db.add(rule)
    db.commit()
    return {
        "id": rule.id,
        "match_type": rule.match_type,
        "match_value": rule.match_value,
        "category_id": rule.category_id,
        "active": rule.active,
        "version": rule.version,
    }


@router.get("/rules")
def list_rules(db: Session = Depends(session)) -> list[dict[str, object]]:
    return [
        {
            "id": rule.id,
            "match_type": rule.match_type,
            "match_value": rule.match_value,
            "category_id": rule.category_id,
            "active": rule.active,
            "version": rule.version,
        }
        for rule in db.query(ClassificationRule).order_by(ClassificationRule.priority).all()
    ]


@router.post("/actions", status_code=201)
def create_action(payload: ActionCreate, db: Session = Depends(session)) -> dict[str, object]:
    action = ActionItem(**payload.model_dump())
    db.add(action)
    db.commit()
    return action_payload(action)


def action_payload(action: ActionItem) -> dict[str, object]:
    return {
        "id": action.id,
        "type": action.type,
        "title": action.title,
        "reason_code": action.reason_code,
        "saving_type": action.saving_type,
        "saving_amount_clp": action.saving_amount_clp,
        "status": action.status,
        "snoozed_until": action.snoozed_until,
        "version": action.version,
    }


@router.get("/actions")
def list_actions(db: Session = Depends(session)) -> list[dict[str, object]]:
    return [action_payload(action) for action in db.query(ActionItem).order_by(ActionItem.created_at).all()]


@router.patch("/actions/{action_id}")
def update_action(
    action_id: str, payload: ActionUpdate, db: Session = Depends(session)
) -> dict[str, object]:
    action = db.get(ActionItem, action_id)
    if action is None:
        raise HTTPException(404, "ACTION_NOT_FOUND")
    if action.version != payload.expected_version:
        raise HTTPException(409, "VERSION_CONFLICT")
    action.status = payload.status
    action.snoozed_until = payload.snoozed_until
    action.version += 1
    db.commit()
    return action_payload(action)


@router.post("/review-sessions", status_code=201)
def start_review(db: Session = Depends(session)) -> dict[str, object]:
    review = ReviewSession()
    db.add(review)
    db.commit()
    return review_payload(review)


def review_payload(review: ReviewSession) -> dict[str, object]:
    return {
        "id": review.id,
        "started_at": review.started_at,
        "completed_at": review.completed_at,
        "active_seconds": review.active_seconds,
        "completed": review.completed,
        "version": review.version,
    }


@router.post("/review-sessions/{review_id}/heartbeat")
def heartbeat_review(review_id: str, db: Session = Depends(session)) -> dict[str, object]:
    review = db.get(ReviewSession, review_id)
    if review is None or review.completed:
        raise HTTPException(409, "REVIEW_SESSION_INACTIVE")
    now = datetime.now(UTC)
    previous = datetime.fromisoformat(review.last_heartbeat_at)
    review.active_seconds += min(max(round((now - previous).total_seconds()), 0), 60)
    review.last_heartbeat_at = now.isoformat()
    review.version += 1
    db.commit()
    return review_payload(review)


@router.post("/review-sessions/{review_id}/complete")
def complete_review(review_id: str, db: Session = Depends(session)) -> dict[str, object]:
    review = db.get(ReviewSession, review_id)
    if review is None or review.completed:
        raise HTTPException(409, "REVIEW_SESSION_INACTIVE")
    review.completed = True
    review.completed_at = datetime.now(UTC).isoformat()
    review.version += 1
    db.commit()
    return review_payload(review)


@router.post("/imports/validate")
async def validate_import(
    request: Request,
    account_id: str = Form(),
    mapping_json: str = Form(),
    date_format: str = Form("%d-%m-%Y"),
    save_profile: bool = Form(False),
    file: UploadFile = File(),
) -> dict[str, object]:
    if not file.filename:
        raise HTTPException(422, "FILE_UNSUPPORTED")
    try:
        mapping = json.loads(mapping_json)
        service = ImportService(request.app.state.database, request.app.state.settings.data_dir)
        return service.validate(
            account_id,
            file.filename,
            await file.read(),
            mapping,
            date_format,
            save_profile,
        )
    except (json.JSONDecodeError, ImportValidationError) as exc:
        code = str(exc) if str(exc).isupper() else "MAPPING_INVALID"
        raise HTTPException(422, code) from exc


@router.post("/imports/{session_id}/commit")
def commit_import(session_id: str, request: Request) -> dict[str, object]:
    try:
        return ImportService(request.app.state.database, request.app.state.settings.data_dir).commit(
            session_id
        )
    except ImportValidationError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/assistant/query")
def assistant_query(payload: AssistantQuery, request: Request) -> dict[str, object]:
    if not request.app.state.settings.llm_api_key:
        raise HTTPException(424, "PROVIDER_NOT_CONFIGURED")
    try:
        with request.app.state.database.session() as db:
            answer = answer_question(
                db, request.app.state.settings, payload.question, payload.messages
            )
        return answer.model_dump()
    except ProviderFailure as exc:
        raise HTTPException(exc.status_code, exc.code) from exc


@router.post("/providers/test")
def test_provider(payload: ProviderTestRequest, request: Request) -> dict[str, object]:
    if not request.app.state.settings.llm_api_key:
        raise HTTPException(424, "PROVIDER_NOT_CONFIGURED")
    return {"status": "configured", "provider": payload.provider_name or "compatible"}
