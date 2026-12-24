from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class ApprovalDecision:
    external_id: str
    decision: str  # approved | rejected
    reviewer: str
    reason: str
    decided_at: str


class LeadApprovalQueue:
    def __init__(self) -> None:
        self._decisions: dict[str, ApprovalDecision] = {}

    def decide(
        self,
        external_id: str,
        decision: str,
        reviewer: str,
        reason: str = "",
    ) -> tuple[ApprovalDecision, bool]:
        normalized = decision.strip().lower()
        if normalized not in {"approved", "rejected"}:
            raise ValueError("decision must be 'approved' or 'rejected'")

        existing = self._decisions.get(external_id)
        if existing is not None:
            return existing, True

        record = ApprovalDecision(
            external_id=external_id,
            decision=normalized,
            reviewer=reviewer.strip() or "system",
            reason=reason.strip(),
            decided_at=datetime.now(timezone.utc).isoformat(),
        )
        self._decisions[external_id] = record
        return record, False

    def get(self, external_id: str) -> ApprovalDecision | None:
        return self._decisions.get(external_id)

    @property
    def count(self) -> int:
        return len(self._decisions)
