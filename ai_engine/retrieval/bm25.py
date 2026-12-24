from dataclasses import dataclass
import re

from ai_engine.rag.chunker import CodeChunk


@dataclass(frozen=True)
class RankedChunk:
    chunk: CodeChunk
    score: float


def bm25_keyword_search(query: str, chunks: list[CodeChunk], top_k: int = 5) -> list[RankedChunk]:
    tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9_]+", query)]
    if not tokens:
        return []

    scored: list[RankedChunk] = []
    for chunk in chunks:
        haystack = f"{chunk.symbol_name} {chunk.file_path} {chunk.text}".lower()
        score = sum(haystack.count(tok) for tok in tokens)
        if score > 0:
            scored.append(RankedChunk(chunk=chunk, score=float(score)))

    scored.sort(key=lambda r: r.score, reverse=True)
    return scored[:top_k]
