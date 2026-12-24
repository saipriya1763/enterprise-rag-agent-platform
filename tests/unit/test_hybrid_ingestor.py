from pathlib import Path

from ai_engine.rag.hybrid_ingestor import ingest_hybrid_workspace


def test_hybrid_ingestor_combines_code_and_docs(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("def handle():\n    return 'ok'\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Setup\nRun pytest.\n", encoding="utf-8")
    (tmp_path / "README_dup.md").write_text("# Setup\nRun pytest.\n", encoding="utf-8")

    summary = ingest_hybrid_workspace(tmp_path)
    assert summary.code_files == 1
    assert summary.doc_files == 2
    assert summary.total_raw == 3
    assert summary.unique_items == 2
    types = {item.source_type for item in summary.items}
    assert types == {"code", "doc"}
