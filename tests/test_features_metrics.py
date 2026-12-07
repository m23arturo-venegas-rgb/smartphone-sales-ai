import math

import numpy as np
import pandas as pd
import pytest

from ml.evaluation.metrics import all_metrics, interval_coverage, mae, mape_nonzero, rmse, smape, wape
from ml.features.build import FEATURES, TARGET, build_inference_frame, build_training_frame


def _series(units, brand="A", model="a1", start="2023-01-01"):
    n = len(units)
    return pd.DataFrame({"period": pd.date_range(start, periods=n, freq="MS"), "brand": brand, "model": model,
                         "segment": "media", "units": units, "avg_price": 100.0, "promo_share": 0.0})


def test_target_alignment():
    df = _series(list(range(1, 25)))
    f = build_training_frame(df, 3)
    row = f[(f["origin_period"] == pd.Timestamp("2023-06-01")) & (f["horizon"] == 2)].iloc[0]
    assert row["lag_0"] == 6 and row[TARGET] == 8
    assert row["target_period"] == pd.Timestamp("2023-08-01")
    assert np.isnan(row["same_month_last_year"])  # 2022-08 no existe en el histórico


def test_same_month_last_year_uses_target_month():
    df = _series(list(range(1, 31)))
    f = build_training_frame(df, 3)
    row = f[(f["origin_period"] == pd.Timestamp("2024-03-01")) & (f["horizon"] == 3)].iloc[0]
    # objetivo 2024-06 (valor 18); mismo mes año anterior 2023-06 -> valor 6
    assert row[TARGET] == 18 and row["same_month_last_year"] == 6


def test_no_future_leakage():
    """Cambiar valores posteriores al origen no debe alterar las variables de ese origen."""
    base = _series(list(np.arange(1, 31, dtype=float)))
    altered = base.copy()
    altered.loc[altered["period"] > pd.Timestamp("2024-01-01"), "units"] = 999
    f1 = build_training_frame(base, 3)
    f2 = build_training_frame(altered, 3)
    key = (f1["origin_period"] == pd.Timestamp("2024-01-01"))
    cols = [c for c in FEATURES if c not in ("brand", "segment")]
    pd.testing.assert_frame_equal(f1.loc[key, cols].reset_index(drop=True), f2.loc[key, cols].reset_index(drop=True))
    assert not f1.loc[key, TARGET].equals(f2.loc[key, TARGET])  # el objetivo sí cambia


def test_inference_frame_starts_at_last_period():
    df = pd.concat([_series([5] * 14), _series([3] * 14, model="a2")])
    X = build_inference_frame(df, "A", "a1", [1, 2, 3])
    assert (X["origin_period"] == pd.Timestamp("2024-02-01")).all()
    assert X["horizon"].tolist() == [1, 2, 3]
    assert X["brand_units_lag_0"].iat[0] == 8  # suma de la marca en el origen
    with pytest.raises(KeyError):
        build_inference_frame(df, "A", "zz")


def test_metrics_known_values():
    y, p = [10, 0, 5], [8, 1, 5]
    assert mae(y, p) == pytest.approx(1.0)
    assert rmse(y, p) == pytest.approx(math.sqrt(5 / 3))
    assert wape(y, p) == pytest.approx(3 / 15)
    mape, zeros = mape_nonzero(y, p)
    assert zeros == 1 and mape == pytest.approx((0.2 + 0) / 2)
    assert smape([0, 0], [0, 0]) == 0.0
    assert math.isnan(wape([0, 0], [1, 1]))
    assert interval_coverage([1, 5], [0, 6], [2, 7]) == 0.5
    assert set(all_metrics(y, p)) >= {"mae", "rmse", "wape", "smape", "mape_nonzero", "r2", "n"}
