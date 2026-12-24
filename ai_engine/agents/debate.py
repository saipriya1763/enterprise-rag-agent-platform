from dataclasses import dataclass, field


@dataclass
class DebatePosition:
    agent: str
    proposal: str
    confidence: float


@dataclass
class DebateResult:
    question: str
    positions: list[DebatePosition]
    critique: str
    consensus: str
    confidence: float
    rounds: int = 1
    metadata: dict[str, object] = field(default_factory=dict)


def run_multi_agent_debate(question: str, context: list[str]) -> DebateResult:
    grounded = bool(context)
    snippet = context[0][:140] if grounded else "No verified context provided."

    proposer_a = DebatePosition(
        agent="proposer_conservative",
        proposal=f"Answer strictly from retrieved evidence: {snippet}",
        confidence=0.82 if grounded else 0.35,
    )
    proposer_b = DebatePosition(
        agent="proposer_analytical",
        proposal=(
            f"Synthesize evidence and flag edge cases for: {question}"
            if grounded
            else "Refuse or request human review due to missing evidence."
        ),
        confidence=0.76 if grounded else 0.9,
    )

    if grounded:
        critique = "Both proposals align on grounded evidence; prefer conservative citation-backed synthesis."
        consensus = f"{proposer_a.proposal} | Validation: {proposer_b.proposal}"
        final_conf = round((proposer_a.confidence + proposer_b.confidence) / 2, 2)
    else:
        critique = "Insufficient context detected; analytical agent correctly recommends refusal."
        consensus = "Insufficient grounded evidence. Escalate to human approval or search fallback."
        final_conf = proposer_b.confidence

    return DebateResult(
        question=question,
        positions=[proposer_a, proposer_b],
        critique=critique,
        consensus=consensus,
        confidence=final_conf,
        rounds=1,
        metadata={"grounded": grounded, "context_count": len(context)},
    )
