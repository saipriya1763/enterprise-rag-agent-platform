from dataclasses import dataclass

from ai_engine.rag.chunker import CodeChunk
from ai_engine.retrieval.bm25 import bm25_keyword_search


@dataclass(frozen=True)
class EvalCase:
    query: str
    expected_symbols: set[str]


@dataclass(frozen=True)
class EvalReport:
    total: int
    recall_at_k: float
    refusal_rate: float


def evaluate_retrieval(
    cases: list[EvalCase],
    chunks: list[CodeChunk],
    k: int = 3,
) -> EvalReport:
    if not cases:
        return EvalReport(total=0, recall_at_k=0.0, refusal_rate=0.0)

    recalls: list[float] = []
    refusals = 0

    for case in cases:
        hits = bm25_keyword_search(case.query, chunks, top_k=k)
        if not hits:
            refusals += 1
            recalls.append(0.0)
            continue
        retrieved = {h.chunk.symbol_name for h in hits}
        matched = len(retrieved & case.expected_symbols)
        recalls.append(matched / max(1, len(case.expected_symbols)))

    return EvalReport(
        total=len(cases),
        recall_at_k=round(sum(recalls) / len(cases), 4),
        refusal_rate=round(refusals / len(cases), 4),
    )
