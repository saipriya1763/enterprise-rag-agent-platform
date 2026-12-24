import json
from pathlib import Path

from backend.core.tracing import SpanRecord
from observability.metrics.cost_tracker import CostTracker
from observability.tracing.exporter import export_spans_jsonl, export_usage_jsonl


def test_jsonl_exporters_roundtrip(tmp_path: Path) -> None:
    spans = [SpanRecord(trace_id="t1", span_id="s1", name="rag.query", duration_ms=12.5)]
    span_file = tmp_path / "spans.jsonl"
    assert export_spans_jsonl(spans, span_file) == 1
    parsed_span = json.loads(span_file.read_text(encoding="utf-8").splitlines()[0])
    assert parsed_span["name"] == "rag.query"

    tracker = CostTracker()
    ev = tracker.record("r1", "rag.query", "offline-fallback", "v1", 100, 50)
    usage_file = tmp_path / "usage.jsonl"
    assert export_usage_jsonl([ev], usage_file) == 1
    parsed_usage = json.loads(usage_file.read_text(encoding="utf-8").splitlines()[0])
    assert parsed_usage["request_id"] == "r1"
