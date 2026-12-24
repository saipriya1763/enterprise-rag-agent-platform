from pathlib import Path

from ai_engine.rag.hybrid_ingestor import ingest_hybrid_workspace
from ai_engine.retrieval.hybrid_search import search_indexed_items


def test_hybrid_search_ranks_code_and_docs(tmp_path: Path) -> None:
    (tmp_path / "auth.py").write_text("def verify_token(token: str) -> bool:\n    return True\n", encoding="utf-8")
    (tmp_path / "runbook.md").write_text("# Token Incident\nRotate signing keys after verify_token alerts.\n", encoding="utf-8")

    summary = ingest_hybrid_workspace(tmp_path)
    all_hits = search_indexed_items("verify_token", summary.items, top_k=5)
    assert len(all_hits) == 2
    assert all_hits[0].item.source_type == "code"

    doc_only = search_indexed_items("signing keys", summary.items, top_k=3, source_type="doc")
    assert len(doc_only) == 1
    assert doc_only[0].item.file_path == "runbook.md"

    empty = search_indexed_items("nonexistent_xyz_999", summary.items, top_k=3)
    assert empty == []
