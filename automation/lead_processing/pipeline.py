from dataclasses import dataclass, field
import hashlib


@dataclass(frozen=True)
class LeadInput:
    email: str
    company: str
    notes: str = ""
    annual_budget_usd: int = 0


@dataclass(frozen=True)
class LeadRecord:
    external_id: str
    email: str
    company: str
    icp_score: int
    confidence: float
    status: str  # approved | pending_approval
    rationale: str
    version: int = 1


class LeadAutomationPipeline:
    def __init__(self, approval_threshold: float = 0.75) -> None:
        self.approval_threshold = approval_threshold
        self._records: dict[str, LeadRecord] = {}
        self.audit_trail: list[str] = []

    @staticmethod
    def compute_external_id(email: str, company: str) -> str:
        norm_email = email.strip().lower()
        norm_company = " ".join(company.strip().lower().split())
        raw = f"{norm_email}|{norm_company}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def process_lead(self, lead: LeadInput) -> tuple[LeadRecord, bool]:
        """Returns (record, was_deduplicated)."""
        ext_id = self.compute_external_id(lead.email, lead.company)
        if ext_id in self._records:
            existing = self._records[ext_id]
            self.audit_trail.append(f"dedup.hit:{ext_id}")
            return existing, True

        score = 20
        rationale_parts: list[str] = []
        confidence = 0.45

        if "@" in lead.email and not lead.email.lower().endswith(("@gmail.com", "@yahoo.com", "@hotmail.com")):
            score += 35
            confidence += 0.25
            rationale_parts.append("corporate email domain")
        else:
            rationale_parts.append("free/personal email domain")

        if lead.annual_budget_usd >= 25000:
            score += 35
            confidence += 0.2
            rationale_parts.append(f"budget ${lead.annual_budget_usd}")

        if len(lead.notes.strip()) >= 15:
            score += 10
            confidence += 0.05
            rationale_parts.append("detailed context")

        confidence = min(1.0, round(confidence, 2))
        status = "approved" if confidence >= self.approval_threshold else "pending_approval"
        record = LeadRecord(
            external_id=ext_id,
            email=lead.email.strip().lower(),
            company=lead.company.strip(),
            icp_score=min(100, score),
            confidence=confidence,
            status=status,
            rationale="; ".join(rationale_parts),
        )
        self._records[ext_id] = record
        self.audit_trail.append(f"lead.upserted:{ext_id}:{status}")
        return record, False

    def approve_lead(self, external_id: str, reviewer: str) -> LeadRecord:
        current = self._records[external_id]
        updated = LeadRecord(
            external_id=current.external_id,
            email=current.email,
            company=current.company,
            icp_score=current.icp_score,
            confidence=current.confidence,
            status="approved",
            rationale=current.rationale,
            version=current.version + 1,
        )
        self._records[external_id] = updated
        self.audit_trail.append(f"lead.approved:{external_id}:by={reviewer}")
        return updated

    @property
    def count(self) -> int:
        return len(self._records)
