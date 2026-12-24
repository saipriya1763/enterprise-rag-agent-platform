from ai_engine.rag.chunker import chunk_python_source
from database.seeds.pgvector_schema import build_chunk_upsert_rows, build_pgvector_ddl


def test_pgvector_ddl_and_upsert_rows() -> None:
    ddl = build_pgvector_ddl(dimensions=384)
    assert "CREATE EXTENSION IF NOT EXISTS vector;" in ddl
    assert "uq_code_chunk_org_hash" in ddl

    chunks = chunk_python_source("def ping():\n    return 'pong'\n", "api/health.py")
    rows = build_chunk_upsert_rows("org-1", "nexus-ai", chunks)
    assert len(rows) == 1
    assert rows[0].content_hash == chunks[0].content_hash
