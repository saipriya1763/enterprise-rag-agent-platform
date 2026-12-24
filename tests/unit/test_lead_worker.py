from automation.lead_processing.pipeline import LeadAutomationPipeline, LeadInput
from automation.workers.lead_worker import run_lead_batch


def test_run_lead_batch_counts_and_dlq() -> None:
    pipe = LeadAutomationPipeline(approval_threshold=0.75)
    batch = [
        LeadInput("vp@enterprise.io", "Enterprise Corp", "Multi-workspace RAG", 60000),
        LeadInput("vp@enterprise.io", "Enterprise Corp", "Multi-workspace RAG", 60000),
        LeadInput("founder@gmail.com", "Small Co", "hi", 0),
        LeadInput("bad-email", "", "broken", 0),
    ]

    summary = run_lead_batch(batch, pipeline=pipe)
    assert summary.processed == 3
    assert summary.created == 2
    assert summary.deduplicated == 1
    assert summary.pending_approval == 1
    assert len(summary.dead_letters) == 1
