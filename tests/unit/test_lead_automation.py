from automation.lead_processing.pipeline import LeadAutomationPipeline, LeadInput


def test_lead_dedup_routing_and_approval() -> None:
    pipe = LeadAutomationPipeline(approval_threshold=0.75)

    messy = LeadInput(
        email="founder@gmail.com",
        company="Acme",
        notes="maybe",
        annual_budget_usd=0,
    )
    rec1, dup1 = pipe.process_lead(messy)
    assert not dup1
    assert rec1.status == "pending_approval"

    rec1_replay, dup_replay = pipe.process_lead(messy)
    assert dup_replay
    assert rec1_replay.external_id == rec1.external_id
    assert pipe.count == 1

    approved = pipe.approve_lead(rec1.external_id, reviewer="ops_lead")
    assert approved.status == "approved"
    assert approved.version == 2

    qualified = LeadInput(
        email="vp@enterprise.io",
        company="Enterprise Corp",
        notes="Looking for multi-workspace RAG deployment",
        annual_budget_usd=50000,
    )
    rec2, dup2 = pipe.process_lead(qualified)
    assert not dup2
    assert rec2.status == "approved"
    assert pipe.count == 2
