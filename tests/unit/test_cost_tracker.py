from observability.metrics.cost_tracker import CostTracker


def test_cost_tracker_attribution_and_retries() -> None:
    tracker = CostTracker()
    ev1 = tracker.record(
        request_id="req-1",
        feature="rag.query",
        model="llama-3.3-70b-versatile",
        prompt_version="v1",
        input_tokens=10_000,
        output_tokens=2_000,
        retries=1,
    )
    ev2 = tracker.record(
        request_id="req-2",
        feature="agent.research",
        model="offline-fallback",
        prompt_version="v1",
        input_tokens=5_000,
        output_tokens=1_000,
        retries=0,
    )

    assert ev1.estimated_cost_usd > 0
    assert ev2.estimated_cost_usd == 0.0
    assert tracker.total_retries() == 1
    totals = tracker.total_by_feature()
    assert "rag.query" in totals and totals["rag.query"] == ev1.estimated_cost_usd
