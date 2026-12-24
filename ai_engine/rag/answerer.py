from dataclasses import dataclass

from ai_engine.rag.chunker import CodeChunk
from ai_engine.retrieval.bm25 import bm25_keyword_search


@dataclass(frozen=True)
class GroundedAnswer:
    answer: str
    citations: list[str]
    refused: bool
    confidence: float


def answer_code_question(
    question: str,
    chunks: list[CodeChunk],
    top_k: int = 3,
    min_score: float = 1.0,
) -> GroundedAnswer:
    hits = bm25_keyword_search(question, chunks, top_k=top_k)
    if not hits or hits[0].score < min_score:
        return GroundedAnswer(
            answer="Insufficient indexed context to answer with verified citations.",
            citations=[],
            refused=True,
            confidence=0.0,
        )

    citations = [h.chunk.citation for h in hits]
    summary_lines = [
        f"- {h.chunk.kind} `{h.chunk.symbol_name}` ({h.chunk.citation})"
        for h in hits
    ]
    confidence = min(1.0, round(hits[0].score / 5.0, 2))
    return GroundedAnswer(
        answer="Relevant symbols found:\n" + "\n".join(summary_lines),
        citations=citations,
        refused=False,
        confidence=confidence,
    )
