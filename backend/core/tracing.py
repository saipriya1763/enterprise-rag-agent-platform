from collections.abc import Callable
from dataclasses import dataclass, field
from functools import wraps
import time
from typing import Any, ParamSpec, TypeVar
import uuid

P = ParamSpec("P")
R = TypeVar("R")


@dataclass
class SpanRecord:
    trace_id: str
    span_id: str
    name: str
    duration_ms: float
    status: str = "ok"
    metadata: dict[str, Any] = field(default_factory=dict)


class TraceCollector:
    def __init__(self) -> None:
        self.spans: list[SpanRecord] = []

    def record(self, span: SpanRecord) -> None:
        self.spans.append(span)


traces = TraceCollector()


def traced(span_name: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            trace_id = str(kwargs.get("trace_id") or uuid.uuid4())
            span_id = str(uuid.uuid4())[:8]
            t0 = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                status = "ok"
                return result
            except Exception as exc:
                status = f"error:{type(exc).__name__}"
                raise
            finally:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                traces.record(
                    SpanRecord(
                        trace_id=trace_id,
                        span_id=span_id,
                        name=span_name,
                        duration_ms=round(elapsed_ms, 2),
                        status=status,
                    )
                )

        return wrapper

    return decorator
