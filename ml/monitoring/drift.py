"""Monitoreo de calidad de datos y deriva (data drift) con PSI.

Compara la distribución de variables clave del periodo de referencia (entrenamiento) contra un
periodo reciente. PSI < 0.1: estable · 0.1–0.25: deriva moderada · > 0.25: deriva significativa
(umbrales convencionales; deben recalibrarse con datos reales).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml.features.build import build_origin_table

MONITORED = ["lag_0", "roll_mean_3", "avg_price_lag_0", "promo_share_lag_0", "brand_share_lag_0"]


def psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    ref = np.asarray(reference, dtype=float)
    cur = np.asarray(current, dtype=float)
    ref, cur = ref[~np.isnan(ref)], cur[~np.isnan(cur)]
    if len(ref) < bins or len(cur) == 0:
        return float("nan")
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3 or len(np.unique(ref)) <= bins:
        # Variable discreta/casi constante: PSI categórico sobre los valores observados
        cats = np.union1d(np.unique(ref), np.unique(cur))
        r = np.array([(ref == v).mean() for v in cats])
        c = np.array([(cur == v).mean() for v in cats])
        r, c = np.clip(r, 1e-6, None), np.clip(c, 1e-6, None)
        return float(np.sum((c - r) * np.log(c / r)))
    edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(ref, edges)[0] / len(ref)
    c = np.histogram(cur, edges)[0] / len(cur)
    r, c = np.clip(r, 1e-6, None), np.clip(c, 1e-6, None)
    return float(np.sum((c - r) * np.log(c / r)))


def status(value: float) -> str:
    if np.isnan(value):
        return "sin_datos"
    return "estable" if value < 0.1 else "moderada" if value < 0.25 else "significativa"


def drift_report(monthly: pd.DataFrame, reference_end: str, recent_months: int = 6) -> dict:
    table = build_origin_table(monthly)
    ref_end = pd.Timestamp(reference_end)
    recent_start = table["origin_period"].max() - pd.DateOffset(months=recent_months - 1)
    ref = table[table["origin_period"] <= ref_end]
    cur = table[table["origin_period"] >= max(recent_start, ref_end + pd.DateOffset(months=1))]
    features = {}
    for col in MONITORED:
        v = psi(ref[col].to_numpy(), cur[col].to_numpy())
        features[col] = {"psi": None if np.isnan(v) else round(v, 4), "status": status(v),
                         "reference_mean": round(float(ref[col].mean()), 3),
                         "recent_mean": round(float(cur[col].mean()), 3) if len(cur) else None}
    quality = {
        "recent_rows": int(len(cur)),
        "recent_missing_price_share": round(float(cur["avg_price_lag_0"].isna().mean()), 4) if len(cur) else None,
        "recent_zero_units_share": round(float((cur["lag_0"] == 0).mean()), 4) if len(cur) else None,
    }
    worst = max((f["psi"] for f in features.values() if f["psi"] is not None), default=None)
    return {"reference_end": str(ref_end.date()),
            "recent_window": [str(cur["origin_period"].min().date()) if len(cur) else None,
                              str(cur["origin_period"].max().date()) if len(cur) else None],
            "features": features, "quality": quality, "overall": status(worst if worst is not None else np.nan)}
