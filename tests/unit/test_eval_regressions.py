from ai_engine.evaluation.harness import EvalReport
from ai_engine.evaluation.regressions import compare_eval_reports


def test_regression_diff_pass_and_block() -> None:
    base = EvalReport(total=20, recall_at_k=0.90, refusal_rate=0.05)
    good = EvalReport(total=20, recall_at_k=0.92, refusal_rate=0.04)
    bad = EvalReport(total=20, recall_at_k=0.70, refusal_rate=0.25)

    ok_diff = compare_eval_reports(base, good)
    assert ok_diff.passed is True
    assert ok_diff.reasons == []

    bad_diff = compare_eval_reports(base, bad)
    assert bad_diff.passed is False
    assert len(bad_diff.reasons) == 2
