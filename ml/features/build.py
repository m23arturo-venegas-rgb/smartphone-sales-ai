"""Ingeniería de variables para pronóstico DIRECTO multi-horizonte.

Para cada serie (marca/modelo), cada mes de origen ``o`` y cada horizonte ``h`` (1..H) se
construye una fila cuyo objetivo es ``units`` en el mes ``o + h``. TODAS las variables usan
información disponible hasta el mes ``o`` inclusive (más el calendario del mes objetivo, que se
conoce de antemano). Esto evita fuga de información: el valor del objetivo y cualquier dato
posterior a ``o`` no intervienen en las variables.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

MAX_HORIZON = 3
LAGS = list(range(0, 12))  # lag_k = unidades en el mes o-k

NUMERIC_FEATURES = [
    "horizon", "lag_0", "lag_1", "lag_2", "lag_3", "lag_5", "lag_11",
    "roll_mean_3", "roll_mean_6", "roll_std_6", "roll_mean_12",
    "same_month_last_year", "model_age_months", "brand_units_lag_0", "brand_share_lag_0",
    "avg_price_lag_0", "promo_share_lag_0", "target_month_sin", "target_month_cos",
]
CATEGORICAL_FEATURES = ["brand", "segment"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "target_units"
KEYS = ["brand", "model", "origin_period", "target_period", "horizon"]


def _series_features(s: pd.DataFrame) -> pd.DataFrame:
    """Variables en el mes de origen para una sola serie (ordenada por periodo, meses consecutivos)."""
    s = s.sort_values("period").reset_index(drop=True)
    u = s["units"].astype(float)
    out = pd.DataFrame({"brand": s["brand"], "model": s["model"], "segment": s["segment"],
                        "origin_period": s["period"]})
    for k in LAGS:
        out[f"lag_{k}"] = u.shift(k)
    out["roll_mean_3"] = u.rolling(3, min_periods=1).mean()
    out["roll_mean_6"] = u.rolling(6, min_periods=1).mean()
    out["roll_std_6"] = u.rolling(6, min_periods=2).std()
    out["roll_mean_12"] = u.rolling(12, min_periods=1).mean()
    out["model_age_months"] = np.arange(len(s), dtype=float)
    out["avg_price_lag_0"] = s["avg_price"].ffill()
    out["promo_share_lag_0"] = s["promo_share"].fillna(0.0)
    out["_units_series"] = [u.values] * len(s)  # referencia para construir objetivos
    return out


def build_origin_table(monthly: pd.DataFrame) -> pd.DataFrame:
    """Una fila por serie y mes de origen con todas las variables conocidas en ese mes."""
    monthly = monthly.copy()
    monthly["period"] = pd.to_datetime(monthly["period"])
    brand_tot = monthly.groupby(["brand", "period"])["units"].sum().rename("brand_units_lag_0")
    frames = [_series_features(s) for _, s in monthly.groupby(["brand", "model"], sort=True)]
    table = pd.concat(frames, ignore_index=True)
    table = table.merge(brand_tot, left_on=["brand", "origin_period"], right_index=True, how="left")
    table["brand_share_lag_0"] = np.where(table["brand_units_lag_0"] > 0,
                                          table["lag_0"] / table["brand_units_lag_0"], 0.0)
    return table


def _add_horizon_columns(table: pd.DataFrame, h: int) -> pd.DataFrame:
    t = table.copy()
    t["horizon"] = h
    t["target_period"] = t["origin_period"] + pd.DateOffset(months=h)
    t["same_month_last_year"] = t[f"lag_{12 - h}"]
    month = t["target_period"].dt.month
    t["target_month_sin"] = np.sin(2 * np.pi * month / 12)
    t["target_month_cos"] = np.cos(2 * np.pi * month / 12)
    return t


def build_training_frame(monthly: pd.DataFrame, max_horizon: int = MAX_HORIZON) -> pd.DataFrame:
    """Filas (origen, horizonte) con objetivo conocido. Solo para entrenamiento/evaluación."""
    table = build_origin_table(monthly)
    rows = []
    for (_, _), grp in table.groupby(["brand", "model"], sort=False):
        units = grp["_units_series"].iat[0]
        n = len(units)
        for h in range(1, max_horizon + 1):
            g = _add_horizon_columns(grp, h)
            pos = np.arange(len(g)) + h
            valid = pos < n
            g = g[valid].copy()
            g[TARGET] = units[pos[valid]]
            rows.append(g)
    return pd.concat(rows, ignore_index=True).drop(columns=["_units_series"])


def build_inference_frame(monthly: pd.DataFrame, brand: str, model: str,
                          horizons: list[int] | None = None) -> pd.DataFrame:
    """Variables en el ÚLTIMO mes disponible de la serie para pronosticar los meses siguientes."""
    horizons = horizons or list(range(1, MAX_HORIZON + 1))
    series = monthly[(monthly["brand"] == brand) & (monthly["model"] == model)]
    if series.empty:
        raise KeyError(f"No hay histórico para {brand} / {model}")
    table = build_origin_table(monthly[monthly["brand"] == brand])
    last = table[table["model"] == model].sort_values("origin_period").tail(1)
    frame = pd.concat([_add_horizon_columns(last, h) for h in horizons], ignore_index=True)
    return frame.drop(columns=["_units_series"])
