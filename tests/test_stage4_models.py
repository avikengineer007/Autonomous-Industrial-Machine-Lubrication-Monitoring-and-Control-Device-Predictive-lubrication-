"""Stage 4 tests: Feature extraction and run-split model training."""

from src.models.train_eval import generate_multi_run_dataset, train_and_evaluate


def test_run_split_no_leakage_and_accuracy():
    df = generate_multi_run_dataset(n_runs=12, steps_per_run=120, seed=7)
    res = train_and_evaluate(df)
    assert set(res["train_runs"]).isdisjoint(set(res["test_runs"]))
    assert res["gb_cls_accuracy"] >= 0.70
    assert res["gb_ttl_mae_min"] < 15.0
