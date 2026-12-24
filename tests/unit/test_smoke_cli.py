from pathlib import Path

from backend.smoke_cli import run_smoke_check


def test_smoke_cli_all_checks_pass(tmp_path: Path) -> None:
    repo = tmp_path / "ws"
    repo.mkdir()
    (repo / "mod.py").write_text("def run_smoke_check():\n    return True\n", encoding="utf-8")

    report = run_smoke_check(repo, tmp_path / "smoke.db")
    assert report["ok"] is True
    assert all(report["checks"].values())
    assert report["audit_lines"] >= 4
