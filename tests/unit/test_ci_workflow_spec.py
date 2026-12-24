from pathlib import Path


def test_ci_workflow_contains_verification_steps() -> None:
    root = Path(r"C:\Users\SAI PRIYA\nexus-ai")
    wf = root / ".github" / "workflows" / "ci.yml"
    assert wf.exists()
    content = wf.read_text(encoding="utf-8")
    assert "python -m pytest -v" in content
    assert "backend.smoke_cli" in content
    assert "backend.readiness_snapshot" in content
