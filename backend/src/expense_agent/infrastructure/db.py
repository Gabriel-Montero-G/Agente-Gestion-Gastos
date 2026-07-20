from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from alembic.config import Config
from sqlalchemy import (
    Boolean,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from alembic import command


def new_id() -> str:
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class SettingsRecord(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    locale: Mapped[str] = mapped_column(String, default="es-CL")
    currency: Mapped[str] = mapped_column(String, default="CLP")
    review_baseline_minutes: Mapped[int] = mapped_column(Integer, default=30)
    classification_threshold_bp: Mapped[int] = mapped_column(Integer, default=8500)
    provider_name: Mapped[str] = mapped_column(String, default="compatible")
    base_url: Mapped[str] = mapped_column(String, default="https://openrouter.ai/api/v1")
    model: Mapped[str] = mapped_column(String, default="nvidia/nemotron-nano-9b-v2:free")
    api_mode: Mapped[str] = mapped_column(String, default="chat_completions")
    version: Mapped[int] = mapped_column(Integer, default=1)


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    type: Mapped[str] = mapped_column(String)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(UTC).isoformat())


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    system_key: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    merged_into_id: Mapped[str | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class Budget(Base):
    __tablename__ = "budgets"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    month: Mapped[str] = mapped_column(String, unique=True)
    total_limit_clp: Mapped[int] = mapped_column(Integer)
    version: Mapped[int] = mapped_column(Integer, default=1)


class CategoryBudget(Base):
    __tablename__ = "category_budgets"

    budget_id: Mapped[str] = mapped_column(ForeignKey("budgets.id"), primary_key=True)
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id"), primary_key=True)
    limit_clp: Mapped[int] = mapped_column(Integer)


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    batch_id: Mapped[str | None] = mapped_column(String, nullable=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    date: Mapped[str] = mapped_column(String, index=True)
    original_description: Mapped[str] = mapped_column(String)
    normalized_description: Mapped[str] = mapped_column(String)
    merchant_key: Mapped[str] = mapped_column(String, index=True)
    amount_clp: Mapped[int] = mapped_column(Integer)
    direction: Mapped[str] = mapped_column(String)
    category_id: Mapped[str | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    confidence_bp: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String, default="manual_review")
    status: Mapped[str] = mapped_column(String, default="active")
    fingerprint: Mapped[str] = mapped_column(String, unique=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class ImportProfile(Base):
    __tablename__ = "import_profiles"
    __table_args__ = (UniqueConstraint("account_id", "format_signature"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    format_signature: Mapped[str] = mapped_column(String)
    mapping_json: Mapped[str] = mapped_column(Text)
    date_format: Mapped[str] = mapped_column(String)
    amount_mode: Mapped[str] = mapped_column(String, default="signed")
    version: Mapped[int] = mapped_column(Integer, default=1)


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    filename_hash: Mapped[str] = mapped_column(String)
    imported_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(UTC).isoformat())
    status: Mapped[str] = mapped_column(String, default="completed")
    counts_json: Mapped[str] = mapped_column(Text, default="{}")
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)


class ImportRowResult(Base):
    __tablename__ = "import_row_results"
    __table_args__ = (UniqueConstraint("batch_id", "source_row"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    batch_id: Mapped[str] = mapped_column(ForeignKey("import_batches.id"), index=True)
    source_row: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[str] = mapped_column(String)
    error_code: Mapped[str | None] = mapped_column(String, nullable=True)
    transaction_id: Mapped[str | None] = mapped_column(ForeignKey("transactions.id"), nullable=True)
    matched_transaction_id: Mapped[str | None] = mapped_column(String, nullable=True)


class ClassificationRule(Base):
    __tablename__ = "classification_rules"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    priority: Mapped[int] = mapped_column(Integer, default=100)
    match_type: Mapped[str] = mapped_column(String)
    match_value: Mapped[str] = mapped_column(String)
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id"))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class ClassificationEvent(Base):
    __tablename__ = "classification_events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"), index=True)
    previous_category_id: Mapped[str | None] = mapped_column(String, nullable=True)
    category_id: Mapped[str | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    source: Mapped[str] = mapped_column(String)
    confidence_bp: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(UTC).isoformat())


class DuplicateCandidate(Base):
    __tablename__ = "duplicate_candidates"
    __table_args__ = (UniqueConstraint("transaction_a_id", "transaction_b_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    transaction_a_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"))
    transaction_b_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"))
    match_type: Mapped[str] = mapped_column(String, default="possible")
    status: Mapped[str] = mapped_column(String, default="pending")
    version: Mapped[int] = mapped_column(Integer, default=1)


class TransferCandidate(Base):
    __tablename__ = "transfer_candidates"
    __table_args__ = (UniqueConstraint("debit_transaction_id", "credit_transaction_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    debit_transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"))
    credit_transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id"))
    status: Mapped[str] = mapped_column(String, default="pending")
    version: Mapped[int] = mapped_column(Integer, default=1)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    merchant_key: Mapped[str] = mapped_column(String, index=True)
    cadence: Mapped[str] = mapped_column(String)
    expected_amount_clp: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String, default="candidate")
    last_reviewed_at: Mapped[str | None] = mapped_column(String, nullable=True)
    next_review_at: Mapped[str | None] = mapped_column(String, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    type: Mapped[str] = mapped_column(String, index=True)
    severity: Mapped[str] = mapped_column(String)
    period: Mapped[str | None] = mapped_column(String, nullable=True)
    entity_type: Mapped[str | None] = mapped_column(String, nullable=True)
    entity_id: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="active")
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(UTC).isoformat())
    version: Mapped[int] = mapped_column(Integer, default=1)


class ActionItem(Base):
    __tablename__ = "action_items"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    type: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    reason_code: Mapped[str] = mapped_column(String)
    saving_type: Mapped[str | None] = mapped_column(String, nullable=True)
    saving_amount_clp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    entity_type: Mapped[str | None] = mapped_column(String, nullable=True)
    entity_id: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="pending")
    snoozed_until: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(UTC).isoformat())
    version: Mapped[int] = mapped_column(Integer, default=1)


class ReviewSession(Base):
    __tablename__ = "review_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    started_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(UTC).isoformat())
    last_heartbeat_at: Mapped[str] = mapped_column(String, default=lambda: datetime.now(UTC).isoformat())
    completed_at: Mapped[str | None] = mapped_column(String, nullable=True)
    active_seconds: Mapped[int] = mapped_column(Integer, default=0)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    version: Mapped[int] = mapped_column(Integer, default=1)


_SEED_CATEGORIES = (
    "Vivienda",
    "Alimentación",
    "Transporte",
    "Salud",
    "Servicios básicos",
    "Suscripciones",
    "Educación",
    "Entretención",
    "Compras personales",
    "Seguros",
    "Comisiones y gastos financieros",
    "Mascotas",
    "Viajes",
    "Regalos y donaciones",
    "Otros",
)


class Database:
    def __init__(self, url: str) -> None:
        self.engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(self.engine, "connect")
        def configure_sqlite(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.close()

        self.sessions = sessionmaker(self.engine, expire_on_commit=False)

    def initialize(self) -> None:
        root = Path(__file__).parents[4]
        config = Config(root / "alembic.ini")
        config.set_main_option("script_location", str(root / "alembic"))
        with self.engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        with self.session() as session:
            if session.get(SettingsRecord, 1) is None:
                session.add(SettingsRecord(id=1))
            existing = session.query(Category).count()
            if not existing:
                session.add_all(
                    Category(name=name, system_key=name.casefold().replace(" ", "_"))
                    for name in _SEED_CATEGORIES
                )
            session.commit()

    def session(self) -> Session:
        return self.sessions()

    def backup(self, target: Path) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".tmp")
        raw = self.engine.raw_connection()
        try:
            import sqlite3

            destination = sqlite3.connect(temporary)
            try:
                driver = raw.driver_connection
                if driver is None:
                    raise RuntimeError("SQLite driver connection is unavailable")
                driver.backup(destination)
            finally:
                destination.close()
            temporary.replace(target)
        finally:
            raw.close()
