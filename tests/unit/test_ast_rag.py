from ai_engine.rag.chunker import chunk_python_source
from ai_engine.retrieval.bm25 import bm25_keyword_search


def test_ast_chunking_and_bm25_citations() -> None:
    sample = """
def verify_token(token: str) -> bool:
    return bool(token)


class AuthService:
    def refresh(self) -> str:
        return "new-token"
"""
    chunks = chunk_python_source(sample, "backend/core/security.py")
    assert [c.symbol_name for c in chunks] == ["verify_token", "AuthService"]
    assert chunks[0].citation == "backend/core/security.py:2-3"

    hits = bm25_keyword_search("AuthService refresh", chunks, top_k=2)
    assert hits
    assert hits[0].chunk.symbol_name == "AuthService"
