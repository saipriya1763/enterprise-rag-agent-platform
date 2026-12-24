import json
from pathlib import Path

from backend.readiness_snapshot import build_readiness_snapshot


def test_readiness_snapshot_generation(tmp_path: Path) -> None:
    repo = Path(r"C:\Users\SAI PRIYA\nexus-ai")
    out = tmp_path / "snap.json"
    snap = build_readiness_snapshot(repo, out)
    assert out.exists()
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["project"] == "enterprise-rag-agent-platform"
    assert loaded["test_functions"] >= 30
    assert any(r["path"] == "/rag/hybrid-query" for r in loaded["endpoints"])
