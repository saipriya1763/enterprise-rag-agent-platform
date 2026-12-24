from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class ToolSpec:
    name: str
    description: str
    required_scope: str
    fn: Callable[[dict[str, object]], dict[str, object]]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self._tools[spec.name] = spec

    def execute(self, name: str, payload: dict[str, object], scopes: set[str]) -> dict[str, object]:
        if name not in self._tools:
            return {"ok": False, "error": f"Unknown tool: {name}"}
        spec = self._tools[name]
        if spec.required_scope not in scopes and "*" not in scopes:
            return {"ok": False, "error": f"Permission denied for tool: {name}"}
        return {"ok": True, "tool": name, "result": spec.fn(payload)}


def route_model_by_complexity(prompt: str, max_cost_tier: str = "medium") -> dict[str, object]:
    word_count = len(prompt.split())
    if word_count <= 20:
        tier, model, est_cost = "low", "fast-local-or-small", 0.0002
    elif word_count <= 80 or max_cost_tier == "medium":
        tier, model, est_cost = "medium", "balanced-rag-model", 0.0015
    else:
        tier, model, est_cost = "high", "reasoning-model", 0.0080
    return {"tier": tier, "model": model, "estimated_cost_usd": est_cost, "word_count": word_count}
