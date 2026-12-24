import argparse
import json

from ai_engine.agents.research_agent import EvidenceItem, run_research_agent


def run_agent_cli(
    objective: str,
    topics: list[str],
    max_steps: int = 4,
    fail_topic: str | None = None,
) -> dict[str, object]:
    def local_fetcher(topic: str) -> EvidenceItem:
        if fail_topic and topic == fail_topic:
            raise TimeoutError(f"Simulated timeout fetching {topic}")
        return EvidenceItem(
            topic=topic,
            source=f"workspace://research/{topic.replace(' ', '_')}",
            summary=f"Collected baseline notes for {topic}.",
            confidence=0.85,
        )

    result = run_research_agent(
        objective=objective,
        checklist=topics,
        fetcher=local_fetcher,
        max_steps=max_steps,
    )
    return {
        "objective": result.objective,
        "status": result.status,
        "steps_used": result.steps_used,
        "max_steps": result.max_steps,
        "critic_approved": result.critic_approved,
        "warnings": result.warnings,
        "evidence": [e.__dict__ for e in result.evidence],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NEXUS AI step-budgeted research agent CLI")
    parser.add_argument("--objective", required=True, help="Research objective")
    parser.add_argument("--topics", required=True, help="Comma-separated checklist topics")
    parser.add_argument("--max-steps", type=int, default=4, help="Hard step ceiling")
    parser.add_argument("--fail-topic", default=None, help="Optional topic to simulate timeout")
    args = parser.parse_args(argv)

    topics = [t.strip() for t in args.topics.split(",") if t.strip()]
    payload = run_agent_cli(
        objective=args.objective,
        topics=topics,
        max_steps=args.max_steps,
        fail_topic=args.fail_topic,
    )
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
