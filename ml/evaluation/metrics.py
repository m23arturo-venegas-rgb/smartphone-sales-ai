"""Métricas de error para pronóstico de unidades.

* MAE y RMSE: en unidades.
* WAPE = sum|e| / sum|y|: robusta con ceros; métrica principal de selección.
* sMAPE: simétrica, se define 0 cuando y = ŷ = 0.
* MAPE: SOLO sobre observaciones con y != 0; se informa cuántas se excluyeron.
* R²: se informa como referencia; en series con fuerte heterogeneidad entre modelos puede ser engañoso.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _arr(y) -> np.ndarray:
    return np.asarray(y, dtype=float)


def mae(y, p) -> float:
    return float(np.mean(np.abs(_arr(y) - _arr(p))))


def rmse(y, p) -> float:
    return float(np.sqrt(np.mean((_arr(y) - _arr(p)) ** 2)))


def wape(y, p) -> float:
    y, p = _arr(y), _arr(p)
    denom = np.sum(np.abs(y))
    return float(np.sum(np.abs(y - p)) / denom) if denom > 0 else float("nan")


def smape(y, p) -> float:
    y, p = _arr(y), _arr(p)
    denom = np.abs(y) + np.abs(p)
    ratio = np.divide(2 * np.abs(y - p), denom, out=np.zeros_like(denom), where=denom > 0)
    return float(np.mean(ratio))


def mape_nonzero(y, p) -> tuple[float, int]:
    """Devuelve (MAPE sobre y != 0, número de observaciones excluidas por y == 0)."""
    y, p = _arr(y), _arr(p)
    mask = y != 0
    if not mask.any():
        return float("nan"), int((~mask).sum())
    return float(np.mean(np.abs((y[mask] - p[mask]) / y[mask]))), int((~mask).sum())


def r2(y, p) -> float:
    y, p = _arr(y), _arr(p)
    ss_tot = np.sum((y - y.mean()) ** 2)
    return float(1 - np.sum((y - p) ** 2) / ss_tot) if ss_tot > 0 else float("nan")


def all_metrics(y, p) -> dict[str, float]:
    mape, zeros = mape_nonzero(y, p)
    return {
        "mae": mae(y, p), "rmse": rmse(y, p), "wape": wape(y, p), "smape": smape(y, p),
        "mape_nonzero": mape, "mape_zeros_excluded": float(zeros), "r2": r2(y, p), "n": float(len(_arr(y))),
    }


def metrics_by(df: pd.DataFrame, by: str, y: str = "y_true", p: str = "y_pred") -> pd.DataFrame:
    rows = []
    for key, g in df.groupby(by):
        rows.append({by: key, **all_metrics(g[y], g[p])})
    return pd.DataFrame(rows)


def interval_coverage(y, lower, upper) -> float:
    y, lo, hi = _arr(y), _arr(lower), _arr(upper)
    return float(np.mean((y >= lo) & (y <= hi)))
