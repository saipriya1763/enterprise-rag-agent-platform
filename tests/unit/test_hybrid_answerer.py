from pathlib import Path

from ai_engine.rag.hybrid_answerer import answer_hybrid_question
from ai_engine.rag.hybrid_ingestor import ingest_hybrid_workspace


def test_hybrid_answerer_citations_and_refusal(tmp_path: Path) -> None:
    (tmp_path / "service.py").write_text("def retry_job():\n    return True\n", encoding="utf-8")
    (tmp_path / "ops.md").write_text("# Retries\nretry_job runs with backoff.\n", encoding="utf-8")

    summary = ingest_hybrid_workspace(tmp_path)
    ok = answer_hybrid_question("retry_job", summary.items, top_k=3)
    assert not ok.refused
    assert "service.py:1-2" in ok.citations
    assert "ops.md:1-2" in ok.citations

    refused = answer_hybrid_question("completely_unrelated_xyz_query", summary.items)
    assert refused.refused
    assert refused.citations == []
