import hashlib
import re
import unicodedata
from decimal import Decimal, InvalidOperation

from expense_agent.domain.models import TransactionInput

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")


def normalize_description(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value)
    normalized = _CONTROL.sub(" ", normalized)
    return _WHITESPACE.sub(" ", normalized).strip().upper()


def merchant_key(value: str) -> str:
    normalized = normalize_description(value)
    removable = ("COMPRA ", "PAGO ", "POS ", "WEBPAY ", "TRANSACCION ")
    for token in removable:
        if normalized.startswith(token):
            normalized = normalized[len(token) :]
            break
    return normalized.strip()


def parse_amount(value: str | int | float | Decimal) -> int:
    if isinstance(value, bool):
        raise ValueError("boolean is not a valid amount")
    if isinstance(value, int):
        return value
    text = str(value).strip().replace("$", "").replace("CLP", "").replace(" ", "")
    if not text:
        raise ValueError("amount is empty")
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    elif text.count(".") > 1 or (text.count(".") == 1 and len(text.rsplit(".", 1)[1]) == 3):
        text = text.replace(".", "")
    try:
        decimal = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("amount is invalid") from exc
    if not decimal.is_finite() or decimal != decimal.to_integral_value():
        raise ValueError("CLP amount must be an integer")
    return int(decimal)


def fingerprint(transaction: TransactionInput) -> str:
    payload = "|".join(
        (
            transaction.account_id,
            transaction.date.isoformat(),
            transaction.direction,
            str(transaction.amount_clp),
            normalize_description(transaction.original_description),
        )
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

