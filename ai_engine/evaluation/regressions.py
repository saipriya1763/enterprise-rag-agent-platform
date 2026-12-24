from dataclasses import dataclass

from ai_engine.evaluation.harness import EvalReport


@dataclass(frozen=True)
class RegressionDiff:
    baseline_recall: float
    candidate_recall: float
    recall_delta: float
    baseline_refusal_rate: float
    candidate_refusal_rate: float
    refusal_delta: float
    max_recall_drop: float
    max_refusal_increase: float
    passed: bool
    reasons: list[str]


def compare_eval_reports(
    baseline: EvalReport,
    candidate: EvalReport,
    max_recall_drop: float = 0.05,
    max_refusal_increase: float = 0.10,
) -> RegressionDiff:
    recall_delta = round(candidate.recall_at_k - baseline.recall_at_k, 4)
    refusal_delta = round(candidate.refusal_rate - baseline.refusal_rate, 4)
    reasons: list[str] = []

    if recall_delta < -abs(max_recall_drop):
        reasons.append(
            f"recall_at_k dropped by {abs(recall_delta):.4f} (limit {max_recall_drop:.4f})"
        )
    if refusal_delta > abs(max_refusal_increase):
        reasons.append(
            f"refusal_rate rose by {refusal_delta:.4f} (limit {max_refusal_increase:.4f})"
        )

    return RegressionDiff(
        baseline_recall=baseline.recall_at_k,
        candidate_recall=candidate.recall_at_k,
        recall_delta=recall_delta,
        baseline_refusal_rate=baseline.refusal_rate,
        candidate_refusal_rate=candidate.refusal_rate,
        refusal_delta=refusal_delta,
        max_recall_drop=max_recall_drop,
        max_refusal_increase=max_refusal_increase,
        passed=len(reasons) == 0,
        reasons=reasons,
    )
