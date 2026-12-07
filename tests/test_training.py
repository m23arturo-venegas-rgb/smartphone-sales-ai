import json

import joblib
import numpy as np
import pandas as pd
import pytest

from ml.features.build import build_training_frame
from ml.inference.predictor import ModelNotAvailableError, Predictor, reorder_plan
from ml.training.train import make_split


def test_split_is_temporal_and_disjoint(monthly):
    frame = build_training_frame(monthly)
    split = make_split(frame)
    ends = [b for _, b in split.folds]
    starts = [a for a, _ in split.folds]
    assert all(e < split.test_start for e in ends)
    assert all(starts[i + 1] > ends[i] for i in range(len(ends) - 1))
    months = np.sort(frame["target_period"].unique())
    assert (months >= split.test_start).sum() == 6


def test_split_rejects_short_history(monthly):
    short = monthly[monthly["period"] >= monthly["period"].max() - pd.DateOffset(months=15)]
    with pytest.raises(ValueError, match="Histórico insuficiente"):
        make_split(build_training_frame(short))


def test_training_produces_artifacts_and_metrics(trained, demo_source):
    vdir = trained["dir"]
    for name in ("model.joblib", "metadata.json", "metrics.json", "backtest_comparison.csv", "test_predictions.csv"):
        assert (vdir / name).exists(), name
    meta = json.loads((vdir / "metadata.json").read_text(encoding="utf-8"))
    assert meta["data_origin"] == "SYNTHETIC_DEMO" and meta["is_real_data"] is False
    assert meta["data_version"] and meta["algorithm"] in {"naive_last", "seasonal_naive", "moving_average_3",
                                                          "hist_gradient_boosting"}
    m = trained["metrics"]
    assert 0 <= m["test"]["wape"] < 2 and 0 <= m["test"]["interval_coverage_80"] <= 1
    assert m["test_best_baseline"]["algorithm"] in {"naive_last", "seasonal_naive", "moving_average_3"}
    assert len(trained["comparison"]) == 4
    assert json.loads((demo_source.models_dir / "latest.json").read_text())["version"] == trained["version"]


def test_test_period_not_used_for_selection(trained):
    """La comparación de candidatos solo contiene meses de backtest (anteriores a la prueba)."""
    bt = pd.read_csv(trained["dir"] / "backtest_predictions_best.csv", parse_dates=["target_period"])
    assert bt["target_period"].max() < pd.Timestamp(trained["metadata"]["split"]["test_start"])


def test_predictor_load_and_forecast(trained, demo_source, monthly):
    pred = Predictor.load_latest(demo_source.models_dir)
    assert pred.version == trained["version"]
    last = monthly["period"].max()
    active = monthly[monthly["period"] == last][["brand", "model"]].iloc[0]
    pts = pred.forecast(monthly, active["brand"], active["model"], 3)
    assert [p.horizon for p in pts] == [1, 2, 3]
    assert all(p.lower_80 <= p.predicted_units <= p.upper_80 and p.predicted_units >= 0 for p in pts)
    assert pts[0].origin_period == str(last.date())
    with pytest.raises(ValueError):
        pred.forecast(monthly, active["brand"], active["model"], 4)


def test_serialized_bundle_contains_preprocessing(trained):
    bundle = joblib.load(trained["dir"] / "model.joblib")
    assert {"model", "metadata", "interval_quantiles"} <= set(bundle)
    assert set(bundle["interval_quantiles"]) == {1, 2, 3}


def test_missing_model_raises(tmp_path):
    with pytest.raises(ModelNotAvailableError):
        Predictor.load_latest(tmp_path)


def test_reorder_plan(trained, demo_source, monthly):
    pred = Predictor.load_latest(demo_source.models_dir)
    last = monthly[monthly["period"] == monthly["period"].max()].iloc[0]
    pts = pred.forecast(monthly, last["brand"], last["model"], 3)
    plan = reorder_plan(pts, stock_on_hand=0, lead_time_months=2)
    assert plan["suggested_order_units"] == int(np.ceil(pts[0].upper_80 + pts[1].upper_80))
    assert reorder_plan(pts, 10_000, 1)["suggested_order_units"] == 0
    with pytest.raises(ValueError):
        reorder_plan(pts, 0, 5)


def test_results_report_marks_synthetic(trained, demo_source, tmp_path):
    from ml.training.report import write_results_report

    path = write_results_report(trained, demo_source, out_dir=tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "DATOS SINTÉTICOS" in text and trained["version"] in text
    assert "Evaluación final en prueba" in text
