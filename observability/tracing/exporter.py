import json
from pathlib import Path
from typing import Any

from backend.core.tracing import SpanRecord
from observability.metrics.cost_tracker import UsageEvent


def export_spans_jsonl(spans: list[SpanRecord], output_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        for span in spans:
            row: dict[str, Any] = {
                "type": "span",
                "trace_id": span.trace_id,
                "span_id": span.span_id,
                "name": span.name,
                "duration_ms": span.duration_ms,
                "status": span.status,
                "metadata": span.metadata,
            }
            fh.write(json.dumps(row, default=str) + "\n")
    return len(spans)


def export_usage_jsonl(events: list[UsageEvent], output_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        for ev in events:
            row: dict[str, Any] = {
                "type": "usage",
                "request_id": ev.request_id,
                "feature": ev.feature,
                "model": ev.model,
                "prompt_version": ev.prompt_version,
                "input_tokens": ev.input_tokens,
                "output_tokens": ev.output_tokens,
                "retries": ev.retries,
                "estimated_cost_usd": ev.estimated_cost_usd,
            }
            fh.write(json.dumps(row, default=str) + "\n")
    return len(events)
