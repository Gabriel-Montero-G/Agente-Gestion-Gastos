import csv
import hashlib
import io
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from openpyxl import load_workbook

from expense_agent.application.insight_service import refresh_insights
from expense_agent.domain.classification import classify
from expense_agent.domain.models import TransactionInput
from expense_agent.domain.normalization import (
    fingerprint,
    merchant_key,
    normalize_description,
    parse_amount,
)
from expense_agent.infrastructure.db import (
    Category,
    ClassificationRule,
    Database,
    ImportBatch,
    ImportProfile,
    ImportRowResult,
    Transaction,
)


class ImportValidationError(ValueError):
    pass


class ImportService:
    def __init__(self, database: Database, data_dir: Path) -> None:
        self.database = database
        self.root = data_dir / "tmp" / "import-sessions"

    @staticmethod
    def _decode(content: bytes) -> str:
        for encoding in ("utf-8-sig", "utf-8", "cp1252"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise ImportValidationError("FILE_ENCODING_UNSUPPORTED")

    @staticmethod
    def _rows(filename: str, content: bytes) -> tuple[list[str], list[dict[str, Any]]]:
        suffix = Path(filename).suffix.casefold()
        if suffix == ".csv":
            text = ImportService._decode(content)
            sample = text[:8192]
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel
            reader = csv.DictReader(io.StringIO(text), dialect=dialect)
            return list(reader.fieldnames or []), [dict(row) for row in reader]
        if suffix == ".xlsx":
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True, keep_links=False)
            sheet = workbook.active
            if sheet is None:
                workbook.close()
                raise ImportValidationError("FILE_EMPTY")
            values = sheet.iter_rows(values_only=True)
            headers = [str(value or "").strip() for value in next(values)]
            rows = [dict(zip(headers, row, strict=False)) for row in values]
            workbook.close()
            return headers, rows
        raise ImportValidationError("FILE_UNSUPPORTED")

    def validate(
        self,
        account_id: str,
        filename: str,
        content: bytes,
        mapping: dict[str, str],
        date_format: str,
        save_profile: bool,
    ) -> dict[str, Any]:
        if len(content) > 50 * 1024 * 1024:
            raise ImportValidationError("FILE_TOO_LARGE")
        headers, source_rows = self._rows(filename, content)
        if len(source_rows) > 50_000:
            raise ImportValidationError("FILE_TOO_LARGE")
        required = {mapping.get("date"), mapping.get("description")}
        if not required.issubset(set(headers)) or not (
            mapping.get("amount") in headers
            or {mapping.get("debit"), mapping.get("credit")}.issubset(set(headers))
        ):
            raise ImportValidationError("MAPPING_INVALID")

        signature = hashlib.sha256(
            (Path(filename).suffix.casefold() + "|" + "|".join(normalize_description(h) for h in headers)).encode()
        ).hexdigest()
        valid: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []
        duplicate_count = 0
        with self.database.session() as db:
            existing = {value for (value,) in db.query(Transaction.fingerprint).all()}
            for source_row, row in enumerate(source_rows, start=2):
                try:
                    raw_date = row[mapping["date"]]
                    parsed_date = (
                        raw_date.date()
                        if isinstance(raw_date, datetime)
                        else datetime.strptime(str(raw_date).strip(), date_format).date()
                    )
                    description = str(row[mapping["description"]]).strip()
                    if not description:
                        raise ValueError("description is empty")
                    if "amount" in mapping:
                        signed = parse_amount(row[mapping["amount"]])
                    else:
                        debit = parse_amount(row.get(mapping["debit"]) or 0)
                        credit = parse_amount(row.get(mapping["credit"]) or 0)
                        signed = credit - debit
                    if signed == 0:
                        raise ValueError("amount is zero")
                    transaction = TransactionInput(
                        account_id=account_id,
                        date=parsed_date,
                        original_description=description,
                        amount_clp=abs(signed),
                        direction="income" if signed > 0 else "expense",
                    )
                    row_fingerprint = fingerprint(transaction)
                    is_duplicate = row_fingerprint in existing
                    duplicate_count += int(is_duplicate)
                    valid.append(
                        {
                            "source_row": source_row,
                            "date": parsed_date.isoformat(),
                            "original_description": description,
                            "normalized_description": normalize_description(description),
                            "merchant_key": merchant_key(description),
                            "amount_clp": abs(signed),
                            "direction": transaction.direction,
                            "fingerprint": row_fingerprint,
                            "exact_duplicate": is_duplicate,
                        }
                    )
                except (KeyError, TypeError, ValueError) as exc:
                    errors.append(
                        {"source_row": source_row, "code": "ROW_INVALID", "message": str(exc)}
                    )

        session_id = str(uuid4())
        session_dir = self.root / session_id
        session_dir.mkdir(parents=True)
        metadata = {
            "account_id": account_id,
            "filename_hash": hashlib.sha256(content).hexdigest(),
            "format_signature": signature,
            "mapping": mapping,
            "date_format": date_format,
            "save_profile": save_profile,
            "errors": errors,
        }
        (session_dir / "session.json").write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
        with (session_dir / "rows.jsonl").open("w", encoding="utf-8") as stream:
            for row in valid:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        return {
            "import_session_id": session_id,
            "format_signature": signature,
            "mapping": mapping,
            "preview": valid[:20],
            "errors": errors,
            "counts": {
                "valid": len(valid),
                "invalid": len(errors),
                "exact_duplicates": duplicate_count,
            },
        }

    def commit(self, session_id: str) -> dict[str, Any]:
        started = time.perf_counter()
        session_dir = self.root / session_id
        metadata_path = session_dir / "session.json"
        rows_path = session_dir / "rows.jsonl"
        if not metadata_path.exists() or not rows_path.exists():
            raise ImportValidationError("IMPORT_SESSION_EXPIRED")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        rows = [json.loads(line) for line in rows_path.read_text(encoding="utf-8").splitlines()]
        self.database.backup(self.root.parents[1] / "backup" / "last.sqlite3")
        imported = excluded = pending = 0
        with self.database.session() as db:
            try:
                batch = ImportBatch(
                    account_id=metadata["account_id"],
                    filename_hash=metadata["filename_hash"],
                )
                db.add(batch)
                db.flush()
                category_by_name = {item.name: item.id for item in db.query(Category).all()}
                rule_names: dict[str, str] = {}
                for rule in (
                    db.query(ClassificationRule)
                    .filter(ClassificationRule.active.is_(True))
                    .all()
                ):
                    category = db.get(Category, rule.category_id)
                    if category is not None:
                        rule_names[rule.match_value] = category.name
                dictionary = {
                    "SUPERMERCADO": "Alimentación",
                    "METRO": "Transporte",
                    "STREAM": "Suscripciones",
                }
                existing = {
                    value for (value,) in db.query(Transaction.fingerprint).all()
                }
                for row in rows:
                    if row["fingerprint"] in existing:
                        excluded += 1
                        db.add(
                            ImportRowResult(
                                batch_id=batch.id,
                                source_row=row["source_row"],
                                outcome="exact_duplicate",
                            )
                        )
                        continue
                    decision = classify(row["merchant_key"], rule_names, {}, dictionary)
                    transaction = Transaction(
                        batch_id=batch.id,
                        account_id=metadata["account_id"],
                        date=row["date"],
                        original_description=row["original_description"],
                        normalized_description=row["normalized_description"],
                        merchant_key=row["merchant_key"],
                        amount_clp=row["amount_clp"],
                        direction=row["direction"],
                        category_id=category_by_name.get(decision.category or ""),
                        confidence_bp=decision.confidence_bp,
                        source=decision.source,
                        status="active" if decision.confidence_bp >= 8500 else "pending_review",
                        fingerprint=row["fingerprint"],
                    )
                    db.add(transaction)
                    db.flush()
                    db.add(
                        ImportRowResult(
                            batch_id=batch.id,
                            source_row=row["source_row"],
                            outcome="imported",
                            transaction_id=transaction.id,
                        )
                    )
                    imported += 1
                    pending += int(transaction.status == "pending_review")
                    existing.add(row["fingerprint"])
                batch.duration_ms = round((time.perf_counter() - started) * 1000)
                batch.counts_json = json.dumps(
                    {"imported": imported, "excluded": excluded, "rejected": len(metadata["errors"])}
                )
                if metadata["save_profile"]:
                    profile = (
                        db.query(ImportProfile)
                        .filter(
                            ImportProfile.account_id == metadata["account_id"],
                            ImportProfile.format_signature == metadata["format_signature"],
                        )
                        .one_or_none()
                    )
                    if profile is None:
                        db.add(
                            ImportProfile(
                                account_id=metadata["account_id"],
                                format_signature=metadata["format_signature"],
                                mapping_json=json.dumps(metadata["mapping"], ensure_ascii=False),
                                date_format=metadata["date_format"],
                            )
                        )
                refresh_insights(db)
                db.commit()
            except Exception:
                db.rollback()
                raise
        for file in session_dir.iterdir():
            file.unlink()
        session_dir.rmdir()
        return {
            "batch_id": batch.id,
            "imported": imported,
            "excluded": excluded,
            "rejected": len(metadata["errors"]),
            "pending_review": pending,
        }
