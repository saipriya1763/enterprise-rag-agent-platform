from dataclasses import dataclass, field

from automation.lead_processing.pipeline import LeadAutomationPipeline, LeadInput


@dataclass(frozen=True)
class DeadLetterItem:
    email: str
    company: str
    reason: str


@dataclass
class BatchSummary:
    processed: int = 0
    created: int = 0
    deduplicated: int = 0
    pending_approval: int = 0
    dead_letters: list[DeadLetterItem] = field(default_factory=list)


def run_lead_batch(
    leads: list[LeadInput],
    pipeline: LeadAutomationPipeline | None = None,
) -> BatchSummary:
    pipe = pipeline or LeadAutomationPipeline()
    summary = BatchSummary()

    for lead in leads:
        if "@" not in lead.email or not lead.company.strip():
            summary.dead_letters.append(
                DeadLetterItem(
                    email=lead.email,
                    company=lead.company,
                    reason="invalid_email_or_company",
                )
            )
            continue

        record, was_dup = pipe.process_lead(lead)
        summary.processed += 1
        if was_dup:
            summary.deduplicated += 1
        else:
            summary.created += 1
        if record.status == "pending_approval":
            summary.pending_approval += 1

    return summary
