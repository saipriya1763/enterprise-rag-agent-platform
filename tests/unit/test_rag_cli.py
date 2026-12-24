from pathlib import Path

from ai_engine.rag.cli import run_cli


def test_rag_cli_against_local_repo(tmp_path: Path) -> None:
    pkg = tmp_path / "svc"
    pkg.mkdir()
    (pkg / "auth.py").write_text(
        "def verify_session(token: str) -> bool:\n    return bool(token)\n",
        encoding="utf-8",
    )

    out = run_cli(tmp_path, "verify_session", top_k=2)
    assert out["files_scanned"] == 1
    assert out["refused"] is False
    assert "svc/auth.py:1-2" in out["citations"]
