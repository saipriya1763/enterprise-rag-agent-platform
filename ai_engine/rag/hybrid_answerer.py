from dataclasses import dataclass

from ai_engine.rag.hybrid_ingestor import IndexedItem
from ai_engine.retrieval.hybrid_search import search_indexed_items


@dataclass(frozen=True)
class HybridAnswer:
    answer: str
    citations: list[str]
    source_types: list[str]
    refused: bool
    confidence: float


def answer_hybrid_question(
    question: str,
    items: list[IndexedItem],
    top_k: int = 4,
    min_score: float = 1.0,
    source_type: str | None = None,
) -> HybridAnswer:
    hits = search_indexed_items(question, items, top_k=top_k, source_type=source_type)
    if not hits or hits[0].score < min_score:
        return HybridAnswer(
            answer="Insufficient indexed context to answer with verified citations.",
            citations=[],
            source_types=[],
            refused=True,
            confidence=0.0,
        )

    citations = [h.item.citation for h in hits]
    source_types = sorted({h.item.source_type for h in hits})
    lines = [
        f"- [{h.item.source_type}] `{h.item.label}` ({h.item.citation}, score={h.score})"
        for h in hits
    ]
    confidence = min(1.0, round(hits[0].score / 10.0, 2))
    return HybridAnswer(
        answer="Grounded matches:\n" + "\n".join(lines),
        citations=citations,
        source_types=source_types,
        refused=False,
        confidence=confidence,
    )
