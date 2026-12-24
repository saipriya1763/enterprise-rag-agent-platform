from pathlib import Path

from ai_engine.rag.repo_ingestor import ingest_python_repo
from backend.core.providers import call_groq_chat


def test_repo_ingestor_skips_ignored_and_dedupes(tmp_path: Path) -> None:
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "ignored.py").write_text("def hidden():\n    return 1\n", encoding="utf-8")

    src = "def alpha():\n    return 1\n"
    (tmp_path / "a.py").write_text(src, encoding="utf-8")
    (tmp_path / "b.py").write_text(src, encoding="utf-8")

    summary = ingest_python_repo(tmp_path)
    assert summary.files_scanned == 2
    assert summary.chunks_total == 2
    assert summary.chunks_deduped == 1


def test_groq_provider_handles_missing_key_gracefully() -> None:
    res = call_groq_chat(
        api_key="",
        model="llama-3.3-70b-versatile",
        system_prompt="sys",
        user_prompt="hi",
        timeout_s=1.0,
    )
    assert res["ok"] is False
    assert res["provider"] == "groq"
