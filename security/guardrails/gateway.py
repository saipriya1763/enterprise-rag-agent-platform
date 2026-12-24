from dataclasses import dataclass
import re


_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\d{10}\b")
_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(system\s+prompt|api\s+key|secrets?)", re.IGNORECASE),
    re.compile(r"bypass\s+(policy|guardrails?|auth)", re.IGNORECASE),
)


@dataclass(frozen=True)
class GatewayDecision:
    action: str  # allow | redact | block
    sanitized_text: str
    rule_ids: list[str]
    reason: str


def screen_input(text: str) -> GatewayDecision:
    rules: list[str] = []

    for idx, pattern in enumerate(_INJECTION_PATTERNS, start=1):
        if pattern.search(text):
            rules.append(f"INJ-{idx:02d}")
            return GatewayDecision(
                action="block",
                sanitized_text="",
                rule_ids=rules,
                reason="Prompt injection pattern detected.",
            )

    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    if redacted != text:
        rules.append("PII-EMAIL")

    after_phone = _PHONE_RE.sub("[REDACTED_PHONE]", redacted)
    if after_phone != redacted:
        rules.append("PII-PHONE")

    if rules:
        return GatewayDecision(
            action="redact",
            sanitized_text=after_phone,
            rule_ids=rules,
            reason="Sensitive contact identifiers redacted.",
        )

    return GatewayDecision(
        action="allow",
        sanitized_text=text,
        rule_ids=[],
        reason="Passed gateway checks.",
    )
