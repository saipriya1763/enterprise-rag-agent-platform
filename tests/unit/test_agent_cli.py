from ai_engine.agents.cli import run_agent_cli


def test_agent_cli_graceful_degradation() -> None:
    out = run_agent_cli(
        objective="Assess target stack",
        topics=["rag", "pricing", "security", "extra"],
        max_steps=3,
        fail_topic="pricing",
    )
    assert out["steps_used"] == 3
    assert out["status"] == "completed"
    assert any("TimeoutError" in w for w in out["warnings"])
