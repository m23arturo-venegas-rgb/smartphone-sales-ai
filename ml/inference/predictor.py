"""Carga del modelo serializado y generación de pronósticos con intervalos."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.features.build import FEATURES, build_inference_frame
from ml.training.estimators import predict_clipped
from ml.training.train import apply_intervals


class ModelNotAvailableError(RuntimeError):
    pass


@dataclass
class ForecastPoint:
    brand: str
    model: str
    origin_period: str
    target_period: str
    horizon: int
    predicted_units: float
    lower_80: float
    upper_80: float


class Predictor:
    def __init__(self, bundle: dict):
        self.model = bundle["model"]
        self.metadata: dict = bundle["metadata"]
        self.quantiles: dict[int, tuple[float, float]] = {int(k): tuple(v)
                                                           for k, v in bundle["interval_quantiles"].items()}

    @property
    def version(self) -> str:
        return self.metadata["version"]

    @property
    def max_horizon(self) -> int:
        return int(self.metadata["max_horizon"])

    @classmethod
    def load_latest(cls, models_dir: Path) -> Predictor:
        pointer = models_dir / "latest.json"
        if not pointer.exists():
            raise ModelNotAvailableError(f"No hay modelo entrenado en {models_dir}. "
                                         "Ejecuta: python scripts/train_model.py")
        rel = json.loads(pointer.read_text(encoding="utf-8"))["path"]
        return cls(joblib.load(models_dir / rel))

    def forecast(self, monthly: pd.DataFrame, brand: str, model: str, horizon: int) -> list[ForecastPoint]:
        if not 1 <= horizon <= self.max_horizon:
            raise ValueError(f"El horizonte debe estar entre 1 y {self.max_horizon} meses")
        X = build_inference_frame(monthly, brand, model, list(range(1, horizon + 1)))
        pred = predict_clipped(self.model, X[FEATURES])
        lo, hi = apply_intervals(pred, X["horizon"].to_numpy(), self.quantiles)
        return [
            ForecastPoint(brand, model, str(r.origin_period.date()), str(r.target_period.date()), int(r.horizon),
                          round(float(p), 2), round(float(a), 2), round(float(b), 2))
            for r, p, a, b in zip(X.itertuples(), pred, lo, hi, strict=True)
        ]


def reorder_plan(forecast: list[ForecastPoint], stock_on_hand: int, lead_time_months: int,
                 safety: str = "upper") -> dict:
    """Apoyo a inventario con datos que aporta el comercio (existencias y plazo de entrega).

    Demanda durante el plazo = suma del pronóstico (o del límite superior del intervalo 80 %
    como colchón de seguridad) en los ``lead_time_months`` próximos meses. Sugerencia de compra =
    max(0, demanda en plazo - existencias). Es una regla simple y transparente, no una optimización.
    """
    if lead_time_months < 1 or lead_time_months > len(forecast):
        raise ValueError(f"El plazo de entrega debe estar entre 1 y {len(forecast)} meses")
    window = forecast[:lead_time_months]
    expected = float(np.sum([f.predicted_units for f in window]))
    protective = float(np.sum([f.upper_80 if safety == "upper" else f.predicted_units for f in window]))
    return {
        "expected_demand_lead_time": round(expected, 1),
        "protective_demand_lead_time": round(protective, 1),
        "stock_on_hand": stock_on_hand,
        "suggested_order_units": int(max(0, np.ceil(protective - stock_on_hand))),
        "months_of_coverage": round(stock_on_hand / (expected / lead_time_months), 2) if expected > 0 else None,
        "method": "demanda en plazo (límite superior 80 %) − existencias",
    }
