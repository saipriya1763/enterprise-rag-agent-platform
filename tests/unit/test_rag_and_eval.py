from ai_engine.evaluation.harness import EvalCase, evaluate_retrieval
from ai_engine.rag.answerer import answer_code_question
from ai_engine.rag.chunker import chunk_python_source


def test_grounded_answer_refusal_and_eval_harness() -> None:
    sample = """
def verify_token(token: str) -> bool:
    return bool(token)


class AuthService:
    def refresh(self) -> str:
        return "new-token"
"""
    chunks = chunk_python_source(sample, "backend/core/security.py")

    ok = answer_code_question("verify_token", chunks)
    assert not ok.refused
    assert "backend/core/security.py:2-3" in ok.citations

    refused = answer_code_question("kubernetes ingress controller", chunks)
    assert refused.refused
    assert refused.citations == []

    report = evaluate_retrieval(
        [
            EvalCase("verify_token", {"verify_token"}),
            EvalCase("AuthService refresh", {"AuthService"}),
        ],
        chunks,
        k=2,
    )
    assert report.recall_at_k == 1.0
