from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: Literal["checking", "savings", "credit_card", "other"]


class AccountResponse(AccountCreate):
    id: str
    active: bool
    version: int


class AccountUpdate(AccountCreate):
    active: bool = True
    expected_version: int


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class CategoryUpdate(CategoryCreate):
    active: bool = True
    expected_version: int


class CategoryMerge(BaseModel):
    target_category_id: str
    expected_version: int
    confirm: bool


class CategoryLimit(BaseModel):
    category_id: str
    limit_clp: int = Field(ge=0)


class BudgetUpdate(BaseModel):
    total_limit_clp: int = Field(ge=0)
    category_limits: list[CategoryLimit] = []


class SettingsUpdate(BaseModel):
    locale: str = "es-CL"
    currency: Literal["CLP"] = "CLP"
    review_baseline_minutes: int = Field(default=30, gt=0, le=1440)
    classification_threshold_bp: int = Field(default=8500, ge=0, le=10_000)
    provider_name: Literal["openai", "compatible"] = "compatible"
    base_url: str = "https://openrouter.ai/api/v1"
    model: str = "nvidia/nemotron-nano-9b-v2:free"
    api_mode: Literal["responses", "chat_completions"] = "chat_completions"


class RuleCreate(BaseModel):
    match_type: Literal["contains", "equals"]
    match_value: str = Field(min_length=1)
    category_id: str


class TransactionUpdate(BaseModel):
    category_id: str
    expected_version: int
    create_rule: bool = False


class CandidateDecision(BaseModel):
    decision: Literal["confirm", "discard"]
    expected_version: int


class SubscriptionDecision(BaseModel):
    decision: Literal["confirm", "discard", "used", "unused", "snooze"]
    expected_version: int


class ActionCreate(BaseModel):
    type: str
    title: str = Field(min_length=1, max_length=200)
    reason_code: str
    saving_type: Literal["recurring", "one_time"] | None = None
    saving_amount_clp: int | None = Field(default=None, ge=0)
    entity_type: str | None = None
    entity_id: str | None = None


class ActionUpdate(BaseModel):
    status: Literal["pending", "resolved", "dismissed", "snoozed"]
    expected_version: int
    snoozed_until: str | None = None


class AssistantQuery(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    messages: list[dict[str, str]] = []


class ProviderTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider_name: Literal["openai", "compatible"] | None = None
    base_url: str | None = None
    model: str | None = None
