from dataclasses import dataclass
import re

from ai_engine.rag.hybrid_ingestor import IndexedItem


@dataclass(frozen=True)
class HybridHit:
    item: IndexedItem
    score: float


def search_indexed_items(
    query: str,
    items: list[IndexedItem],
    top_k: int = 5,
    source_type: str | None = None,
) -> list[HybridHit]:
    tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9_]+", query)]
    if not tokens:
        return []

    q_lower = query.strip().lower()
    hits: list[HybridHit] = []

    for item in items:
        if source_type and item.source_type != source_type:
            continue

        label_l = item.label.lower()
        path_l = item.file_path.lower()
        text_l = item.text.lower()

        token_score = sum(label_l.count(t) * 3.0 + path_l.count(t) * 1.5 + text_l.count(t) for t in tokens)
        phrase_boost = 5.0 if q_lower and (q_lower in label_l or q_lower in text_l) else 0.0
        total = token_score + phrase_boost
        if total > 0:
            hits.append(HybridHit(item=item, score=round(total, 3)))

    hits.sort(key=lambda h: (h.score, h.item.source_type == "code"), reverse=True)
    return hits[:top_k]
