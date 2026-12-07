"""Entrenamiento, validación temporal y selección de modelo.

Esquema temporal (por mes objetivo):

    |------------- entrenamiento -------------|-- validación (backtest) --|-- prueba --|
                                               4 pliegues x 3 meses         6 meses

* Backtesting de origen rodante: para cada pliegue se entrena con filas cuyo mes objetivo es
  anterior al pliegue y se evalúa en el pliegue. Con estos pliegues se ajustan hiperparámetros y se
  elige el modelo (WAPE medio). El conjunto de prueba NO se usa para ninguna decisión.
* Prueba final: el candidato elegido se reentrena con todo lo anterior a la prueba y se evalúa una vez.
* Intervalos: cuantiles 10 %/90 % de los residuos logarítmicos del backtest, por horizonte; su
  cobertura real se mide en prueba.
* Modelo de producción: mismo algoritmo e hiperparámetros reentrenado con todo el histórico.
"""

from __future__ import annotations

import json
import logging
import platform
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from ml.config import DataSource
from ml.evaluation.metrics import all_metrics, interval_coverage, metrics_by
from ml.features.build import FEATURES, MAX_HORIZON, TARGET, build_training_frame
from ml.training.estimators import BASELINES, SEARCH_SPACE, build_candidate, predict_clipped

logger = logging.getLogger(__name__)

TEST_MONTHS = 6
N_FOLDS = 4
FOLD_MONTHS = 3
MIN_TRAIN_MONTHS = 12
INTERVAL_QUANTILES = (0.10, 0.90)


@dataclass
class Split:
    test_start: pd.Timestamp
    folds: list[tuple[pd.Timestamp, pd.Timestamp]]  # (inicio, fin inclusivo) por mes objetivo


def make_split(frame: pd.DataFrame, test_months: int = TEST_MONTHS, n_folds: int = N_FOLDS,
               fold_months: int = FOLD_MONTHS) -> Split:
    months = np.sort(frame["target_period"].unique())
    needed = test_months + n_folds * fold_months + MIN_TRAIN_MONTHS
    if len(months) < needed:
        raise ValueError(f"Histórico insuficiente: {len(months)} meses objetivo; se requieren ≥ {needed} "
                         f"({MIN_TRAIN_MONTHS} de entrenamiento mínimo + {n_folds}x{fold_months} de "
                         f"validación + {test_months} de prueba).")
    test_start = pd.Timestamp(months[-test_months])
    folds = []
    for k in range(n_folds, 0, -1):
        start_idx = len(months) - test_months - k * fold_months
        folds.append((pd.Timestamp(months[start_idx]), pd.Timestamp(months[start_idx + fold_months - 1])))
    return Split(test_start, folds)


def candidates() -> list[tuple[str, dict]]:
    out = [(name, {}) for name in BASELINES]
    for algo, grid in SEARCH_SPACE.items():
        out.extend((algo, p) for p in grid)
    return out


def backtest(frame: pd.DataFrame, split: Split, algorithm: str, params: dict) -> pd.DataFrame:
    preds = []
    for i, (start, end) in enumerate(split.folds):
        train = frame[frame["target_period"] < start]
        val = frame[(frame["target_period"] >= start) & (frame["target_period"] <= end)]
        model = build_candidate(algorithm, params).fit(train[FEATURES], train[TARGET])
        p = predict_clipped(model, val[FEATURES])
        preds.append(val[["brand", "model", "origin_period", "target_period", "horizon"]].assign(
            fold=i, y_true=val[TARGET].to_numpy(), y_pred=p))
    return pd.concat(preds, ignore_index=True)


def interval_quantiles(bt: pd.DataFrame) -> dict[int, tuple[float, float]]:
    res = np.log1p(bt["y_true"]) - np.log1p(bt["y_pred"])
    q = {}
    for h, r in res.groupby(bt["horizon"]):
        q[int(h)] = (float(np.quantile(r, INTERVAL_QUANTILES[0])), float(np.quantile(r, INTERVAL_QUANTILES[1])))
    return q


def apply_intervals(pred: np.ndarray, horizons: np.ndarray, q: dict[int, tuple[float, float]]):
    lo = np.array([q[int(h)][0] for h in horizons])
    hi = np.array([q[int(h)][1] for h in horizons])
    base = np.log1p(pred)
    return np.clip(np.expm1(base + lo), 0, None), np.clip(np.expm1(base + hi), 0, None)


def _residual_summary(df: pd.DataFrame) -> dict:
    e = df["y_true"] - df["y_pred"]
    return {
        "mean_error_bias": float(e.mean()),
        "median_error": float(e.median()),
        "std_error": float(e.std()),
        "share_overforecast": float((e < 0).mean()),
        "lag1_autocorr_by_series_mean": float(
            df.assign(e=e).sort_values("target_period").groupby(["brand", "model", "horizon"])["e"]
            .apply(lambda s: s.autocorr(1) if len(s) > 2 else np.nan).mean()),
    }


def _mlflow_log(source: DataSource, comparison: pd.DataFrame, best: dict, test_metrics: dict,
                version: str, model_path: Path, data_version: str, tracking_uri: str | None,
                experiment: str) -> dict:
    """Registro en MLflow. Es opcional: si falla, el entrenamiento continúa y se informa."""
    try:
        import mlflow
        import mlflow.sklearn

        if tracking_uri:
            mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment(experiment)
        with mlflow.start_run(run_name=version) as run:
            mlflow.set_tags({"data_origin": source.data_origin, "is_real_data": str(source.is_real_data),
                             "data_version": data_version, "selected_algorithm": best["algorithm"]})
            for _, row in comparison.iterrows():
                with mlflow.start_run(run_name=f"{row['algorithm']}-{row['config_id']}", nested=True):
                    mlflow.log_params({"algorithm": row["algorithm"], **json.loads(row["params"])})
                    mlflow.log_metrics({"backtest_wape": row["wape"], "backtest_mae": row["mae"],
                                        "backtest_rmse": row["rmse"]})
            mlflow.log_params({"algorithm": best["algorithm"], **best["params"]})
            mlflow.log_metrics({f"test_{k}": v for k, v in test_metrics.items() if np.isfinite(v)})
            mlflow.log_artifacts(str(model_path.parent), artifact_path="bundle")
            return {"enabled": True, "run_id": run.info.run_id, "tracking_uri": mlflow.get_tracking_uri()}
    except Exception as exc:  # noqa: BLE001 - MLflow nunca debe romper el entrenamiento
        logger.warning("MLflow no disponible: %s", exc)
        return {"enabled": False, "error": str(exc)[:300]}


def train(monthly: pd.DataFrame, source: DataSource, data_version: str, out_root: Path | None = None,
          use_mlflow: bool = True, tracking_uri: str | None = None,
          experiment: str = "smartphone-sales-forecast", search: list[tuple[str, dict]] | None = None) -> dict:
    out_root = out_root or source.models_dir
    frame = build_training_frame(monthly, MAX_HORIZON)
    split = make_split(frame)
    logger.info("Filas de entrenamiento: %d | prueba desde %s | pliegues %s",
                len(frame), split.test_start.date(), [(a.date(), b.date()) for a, b in split.folds])

    # 1) Backtesting de todos los candidatos (sin tocar prueba)
    rows, bt_store = [], {}
    for cid, (algo, params) in enumerate(search or candidates()):
        bt = backtest(frame, split, algo, params)
        m = all_metrics(bt["y_true"], bt["y_pred"])
        fold_wape = [all_metrics(g["y_true"], g["y_pred"])["wape"] for _, g in bt.groupby("fold")]
        rows.append({"config_id": cid, "algorithm": algo, "params": json.dumps(params, sort_keys=True),
                     "is_baseline": algo in BASELINES, **m, "wape_fold_std": float(np.std(fold_wape))})
        bt_store[cid] = bt
        logger.info("  %-24s cfg=%-3d WAPE=%.4f MAE=%.3f", algo, cid, m["wape"], m["mae"])
    comparison = pd.DataFrame(rows).sort_values("wape").reset_index(drop=True)
    best_row = comparison.iloc[0]
    best = {"algorithm": best_row["algorithm"], "params": json.loads(best_row["params"]),
            "config_id": int(best_row["config_id"])}
    best_baseline = comparison[comparison["is_baseline"]].iloc[0]
    best_bt = bt_store[best["config_id"]]
    q = interval_quantiles(best_bt)

    # 2) Evaluación final única en prueba
    train_rows = frame[frame["target_period"] < split.test_start]
    test_rows = frame[frame["target_period"] >= split.test_start]
    eval_model = build_candidate(best["algorithm"], best["params"]).fit(train_rows[FEATURES], train_rows[TARGET])
    p_test = predict_clipped(eval_model, test_rows[FEATURES])
    lo, hi = apply_intervals(p_test, test_rows["horizon"].to_numpy(), q)
    test_pred = test_rows[["brand", "model", "origin_period", "target_period", "horizon"]].assign(
        y_true=test_rows[TARGET].to_numpy(), y_pred=p_test, lower=lo, upper=hi)
    test_metrics = all_metrics(test_pred["y_true"], test_pred["y_pred"])
    test_metrics["interval_coverage_80"] = interval_coverage(test_pred["y_true"], lo, hi)

    base_model = build_candidate(best_baseline["algorithm"], {}).fit(train_rows[FEATURES], train_rows[TARGET])
    base_test = all_metrics(test_rows[TARGET], predict_clipped(base_model, test_rows[FEATURES]))

    # Importancia por permutación en prueba (solo modelos de ML)
    importance = {}
    if best["algorithm"] not in BASELINES:
        from sklearn.inspection import permutation_importance
        pi = permutation_importance(eval_model, test_rows[FEATURES], test_rows[TARGET], n_repeats=5,
                                    random_state=42, scoring="neg_mean_absolute_error")
        importance = dict(sorted(zip(FEATURES, pi.importances_mean.round(4).tolist(), strict=True),
                                 key=lambda kv: -kv[1]))

    # 3) Modelo de producción: reentrenado con todo el histórico
    prod_model = build_candidate(best["algorithm"], best["params"]).fit(frame[FEATURES], frame[TARGET])
    trained_at = datetime.now(timezone.utc)
    version = f"{source.key}-{trained_at:%Y%m%d%H%M%S}-{best['algorithm']}"
    vdir = out_root / version
    vdir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "version": version, "data_origin": source.data_origin, "is_real_data": source.is_real_data,
        "data_version": data_version, "trained_at": trained_at.isoformat(timespec="seconds"),
        "algorithm": best["algorithm"], "params": best["params"], "features": FEATURES,
        "max_horizon": MAX_HORIZON, "strategy": "direct multi-horizon, modelo global por todas las series",
        "history": {"start": str(monthly["period"].min())[:10], "end": str(monthly["period"].max())[:10],
                    "n_series": int(monthly[["brand", "model"]].drop_duplicates().shape[0]),
                    "n_training_rows": int(len(frame))},
        "split": {"test_start": str(split.test_start.date()),
                  "backtest_folds": [[str(a.date()), str(b.date())] for a, b in split.folds]},
        "interval": {"level": 0.80, "method": "cuantiles empíricos de residuos log del backtest por horizonte",
                     "quantiles": {str(k): v for k, v in q.items()}},
        "environment": {"python": platform.python_version(), "sklearn": sklearn.__version__,
                        "pandas": pd.__version__, "numpy": np.__version__},
    }
    metrics = {
        "selection_metric": "wape (media en backtest)",
        "backtest_best": {k: float(best_row[k]) for k in ("mae", "rmse", "wape", "smape", "mape_nonzero", "r2")},
        "test": test_metrics,
        "test_best_baseline": {"algorithm": best_baseline["algorithm"], **base_test},
        "improvement_vs_baseline_wape_pct": float(100 * (base_test["wape"] - test_metrics["wape"])
                                                  / base_test["wape"]) if base_test["wape"] else None,
        "test_by_horizon": metrics_by(test_pred, "horizon").to_dict(orient="records"),
        "test_by_brand": metrics_by(test_pred, "brand").to_dict(orient="records"),
        "residuals_test": _residual_summary(test_pred),
        "permutation_importance_test_mae": importance,
    }
    bundle = {"model": prod_model, "metadata": metadata, "interval_quantiles": q}
    model_path = vdir / "model.joblib"
    joblib.dump(bundle, model_path)
    (vdir / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    (vdir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2, default=float),
                                       encoding="utf-8")
    comparison.to_csv(vdir / "backtest_comparison.csv", index=False)
    test_pred.to_csv(vdir / "test_predictions.csv", index=False)
    best_bt.to_csv(vdir / "backtest_predictions_best.csv", index=False)

    mlflow_info = (_mlflow_log(source, comparison, best, test_metrics, version, model_path, data_version,
                               tracking_uri, experiment) if use_mlflow else {"enabled": False})
    metadata["mlflow"] = mlflow_info
    (vdir / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    joblib.dump({**bundle, "metadata": metadata}, model_path)
    (out_root / "latest.json").write_text(json.dumps({"version": version, "path": f"{version}/model.joblib"},
                                                     indent=2), encoding="utf-8")
    return {"version": version, "dir": vdir, "metadata": metadata, "metrics": metrics, "comparison": comparison}
