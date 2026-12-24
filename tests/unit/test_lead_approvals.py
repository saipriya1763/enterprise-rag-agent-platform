from automation.lead_processing.approvals import LeadApprovalQueue


def test_lead_approval_queue_idempotency() -> None:
    queue = LeadApprovalQueue()
    first, replay1 = queue.decide("lead-1", "approved", "ops@corp.io", "High ICP")
    assert replay1 is False
    assert first.decision == "approved"

    second, replay2 = queue.decide("lead-1", "rejected", "other@corp.io", "Override")
    assert replay2 is True
    assert second.decision == "approved"
    assert second.reviewer == "ops@corp.io"
    assert queue.count == 1
