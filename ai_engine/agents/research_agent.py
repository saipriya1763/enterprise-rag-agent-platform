from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class EvidenceItem:
    topic: str
    source: str
    summary: str
    confidence: float


@dataclass
class AgentRunResult:
    objective: str
    steps_used: int
    max_steps: int
    status: str
    evidence: list[EvidenceItem] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    critic_approved: bool = False


def run_research_agent(
    objective: str,
    checklist: list[str],
    fetcher: Callable[[str], EvidenceItem],
    max_steps: int = 5,
) -> AgentRunResult:
    evidence: list[EvidenceItem] = []
    warnings: list[str] = []
    steps = 0

    for item in checklist:
        if steps >= max_steps:
            warnings.append(f"Step budget ({max_steps}) reached before completing checklist.")
            break
        steps += 1
        try:
            ev = fetcher(item)
            if ev.source:
                evidence.append(ev)
            else:
                warnings.append(f"Dropped unverified item '{item}' (missing source).")
        except Exception as exc:
            warnings.append(f"Tool failure on '{item}': {type(exc).__name__}")

    critic_approved = len(evidence) > 0 and all(bool(e.source) for e in evidence)
    status = "completed" if evidence else "degraded"
    return AgentRunResult(
        objective=objective,
        steps_used=steps,
        max_steps=max_steps,
        status=status,
        evidence=evidence,
        warnings=warnings,
        critic_approved=critic_approved,
    )
