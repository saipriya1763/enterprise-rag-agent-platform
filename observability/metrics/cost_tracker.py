from dataclasses import dataclass


DEFAULT_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "llama-3.3-70b-versatile": (0.59, 0.79),
    "gemini-2.5-flash": (0.15, 0.60),
    "offline-fallback": (0.0, 0.0),
}


@dataclass(frozen=True)
class UsageEvent:
    request_id: str
    feature: str
    model: str
    prompt_version: str
    input_tokens: int
    output_tokens: int
    retries: int = 0
    estimated_cost_usd: float = 0.0


class CostTracker:
    def __init__(self, pricing_per_1m: dict[str, tuple[float, float]] | None = None) -> None:
        self.pricing = pricing_per_1m or dict(DEFAULT_PRICING_PER_1M)
        self.events: list[UsageEvent] = []

    def estimate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        in_rate, out_rate = self.pricing.get(model, (0.0, 0.0))
        cost = (input_tokens / 1_000_000.0) * in_rate + (output_tokens / 1_000_000.0) * out_rate
        return round(cost, 8)

    def record(
        self,
        request_id: str,
        feature: str,
        model: str,
        prompt_version: str,
        input_tokens: int,
        output_tokens: int,
        retries: int = 0,
    ) -> UsageEvent:
        cost = self.estimate_cost(model, input_tokens, output_tokens)
        event = UsageEvent(
            request_id=request_id,
            feature=feature,
            model=model,
            prompt_version=prompt_version,
            input_tokens=max(0, input_tokens),
            output_tokens=max(0, output_tokens),
            retries=max(0, retries),
            estimated_cost_usd=cost,
        )
        self.events.append(event)
        return event

    def total_by_feature(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for ev in self.events:
            totals[ev.feature] = round(totals.get(ev.feature, 0.0) + ev.estimated_cost_usd, 8)
        return totals

    def total_retries(self) -> int:
        return sum(ev.retries for ev in self.events)
