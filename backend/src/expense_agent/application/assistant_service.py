from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session

from expense_agent.infrastructure.db import Account, Category, SettingsRecord, Transaction
from expense_agent.infrastructure.llm.anonymizer import anonymize_context
from expense_agent.infrastructure.llm.gateway import AssistantAnswer, query_compatible, query_openai


def build_facts(db: Session) -> list[dict[str, Any]]:
    category_names = {item.id: item.name for item in db.query(Category).all()}
    totals: dict[tuple[str, str], int] = defaultdict(int)
    for item in db.query(Transaction).all():
        if item.direction != "expense" or item.status != "active":
            continue
        month = item.date[:7]
        category = category_names.get(item.category_id or "", "Sin categoría")
        totals[(month, category)] += item.amount_clp
    return [
        {
            "id": f"category-{month}-{index}",
            "kind": "category_total",
            "label": category,
            "amount_clp": amount,
            "period": month,
        }
        for index, ((month, category), amount) in enumerate(sorted(totals.items()), start=1)
    ]


def answer_question(
    db: Session, app_settings: Any, question: str, messages: list[dict[str, str]]
) -> AssistantAnswer:
    lowered = question.casefold()
    regulated = (
        "qué acción comprar",
        "dónde invertir",
        "recomienda una inversión",
        "pedir un crédito",
    )
    if any(phrase in lowered for phrase in regulated):
        return AssistantAnswer(
            answer_markdown="Puedo explicar tus gastos, pero no recomendar inversiones ni créditos.",
            disclaimer="Esto no constituye asesoría financiera.",
        )
    record = db.get(SettingsRecord, 1)
    if record is None:
        raise RuntimeError("application settings are not initialized")
    accounts = [item.name for item in db.query(Account).all()]
    merchants = [value for (value,) in db.query(Transaction.merchant_key).distinct().all()]
    history = "\n".join(item.get("content", "") for item in messages[-6:])
    facts = build_facts(db)
    context = anonymize_context(f"{history}\n{question}".strip(), facts, accounts, merchants)
    options = {
        "api_key": app_settings.llm_api_key,
        "base_url": record.base_url,
        "model": record.model,
        "context_json": context.model_dump_json(),
        "allowed_fact_ids": {fact.id for fact in context.facts},
    }
    if record.api_mode == "responses" and record.provider_name == "openai":
        return query_openai(**options)
    return query_compatible(**options)
