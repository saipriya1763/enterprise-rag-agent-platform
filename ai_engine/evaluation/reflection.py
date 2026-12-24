from dataclasses import dataclass


@dataclass
class ReflectionResult:
    final_answer: str
    passed: bool
    iterations: int
    critique: str


def run_self_reflection(draft: str, required_keywords: list[str], max_iterations: int = 2) -> ReflectionResult:
    answer = draft.strip()
    for step in range(1, max_iterations + 1):
        missing = [k for k in required_keywords if k.lower() not in answer.lower()]
        if not missing:
            return ReflectionResult(final_answer=answer, passed=True, iterations=step, critique="All constraints met.")
        answer = f"{answer} (Added required references: {', '.join(missing)})"
    return ReflectionResult(
        final_answer=answer,
        passed=False,
        iterations=max_iterations,
        critique="Max reflection iterations reached.",
    )
