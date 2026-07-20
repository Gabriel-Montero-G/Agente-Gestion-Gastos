from dataclasses import dataclass


@dataclass(frozen=True)
class ClassificationDecision:
    category: str | None
    confidence_bp: int
    source: str
    reason_code: str


def _first_match(merchant: str, rules: dict[str, str]) -> str | None:
    ordered = sorted(rules.items(), key=lambda item: len(item[0]), reverse=True)
    for pattern, category in ordered:
        if pattern.upper() in merchant.upper():
            return category
    return None


def classify(
    merchant_key: str,
    user_rules: dict[str, str],
    correction_history: dict[str, list[str]],
    dictionary: dict[str, str],
) -> ClassificationDecision:
    explicit = _first_match(merchant_key, user_rules)
    if explicit:
        return ClassificationDecision(explicit, 10_000, "user_rule", "USER_RULE_MATCH")

    corrections = correction_history.get(merchant_key, [])
    if corrections:
        latest = corrections[-1]
        consistent = sum(item == latest for item in corrections)
        confidence = 9_500 if consistent >= 2 else 9_000
        reason = "MERCHANT_CORRECTED_TWICE" if consistent >= 2 else "MERCHANT_CORRECTED_ONCE"
        return ClassificationDecision(latest, confidence, "merchant_history", reason)

    matched = _first_match(merchant_key, dictionary)
    if matched:
        return ClassificationDecision(matched, 8_500, "dictionary", "DICTIONARY_MATCH")
    return ClassificationDecision(None, 0, "manual_review", "NO_MATCH")

