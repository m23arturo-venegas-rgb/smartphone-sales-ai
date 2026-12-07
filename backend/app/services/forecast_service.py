"""Servicio de pronóstico: historial desde la BD + modelo serializado + persistencia."""

from __future__ import annotations

import json
import logging
import threading
import uuid
from datetime import date

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.orm import AuditLog, Brand, MonthlySales, PhoneModel, Prediction
from ml.config import DISCLAIMER_SYNTHETIC, DataSource
from ml.inference.predictor import ForecastPoint, ModelNotAvailableError, Predictor

logger = logging.getLogger(__name__)


class SeriesNotFoundError(LookupError):
    pass


class DiscontinuedSeriesError(ValueError):
    """La serie no tiene datos en el último mes disponible: pronosticarla partiría de un origen obsoleto."""


class ForecastService:
    """Mantiene en memoria el predictor activo; se recarga si cambia ``latest.json``."""

    def __init__(self, source: DataSource):
        self.source = source
        self._predictor: Predictor | None = None
        self._loaded_pointer: str | None = None
        self._lock = threading.Lock()

    def _pointer(self) -> str | None:
        p = self.source.models_dir / "latest.json"
        return p.read_text(encoding="utf-8") if p.exists() else None

    @property
    def predictor(self) -> Predictor:
        pointer = self._pointer()
        if pointer is None:
            raise ModelNotAvailableError("No hay modelo entrenado para el origen activo")
        with self._lock:
            if self._predictor is None or pointer != self._loaded_pointer:
                self._predictor = Predictor.load_latest(self.source.models_dir)
                self._loaded_pointer = pointer
                logger.info("Modelo cargado: %s", self._predictor.version)
        return self._predictor

    def is_loaded(self) -> bool:
        try:
            return self.predictor is not None
        except ModelNotAvailableError:
            return False

    def history(self, db: Session, brand: str | None = None) -> pd.DataFrame:
        stmt = (select(MonthlySales.period, Brand.name.label("brand"), PhoneModel.name.label("model"),
                       PhoneModel.segment, MonthlySales.units, MonthlySales.avg_price, MonthlySales.promo_share)
                .join(PhoneModel, MonthlySales.model_id == PhoneModel.id).join(Brand, PhoneModel.brand_id == Brand.id)
                .where(MonthlySales.data_origin == self.source.data_origin))
        if brand:
            stmt = stmt.where(Brand.name == brand)
        df = pd.DataFrame(db.execute(stmt).all())
        if df.empty:
            return df
        df["period"] = pd.to_datetime(df["period"])
        return df

    def last_period(self, db: Session) -> pd.Timestamp:
        from sqlalchemy import func

        return pd.Timestamp(db.scalar(select(func.max(MonthlySales.period))
                                      .where(MonthlySales.data_origin == self.source.data_origin)))

    def forecast(self, db: Session, brand: str, model: str, horizon: int) -> list[ForecastPoint]:
        hist = self.history(db, brand)
        if hist.empty or not ((hist["model"] == model).any()):
            raise SeriesNotFoundError(f"No hay histórico para {brand} / {model} en {self.source.data_origin}")
        last_series = hist.loc[hist["model"] == model, "period"].max()
        last_global = self.last_period(db)
        if last_series < last_global:
            raise DiscontinuedSeriesError(
                f"{brand} / {model} no registra ventas desde {last_series:%Y-%m} (último mes de datos: "
                f"{last_global:%Y-%m}); se considera descontinuado y no se pronostica.")
        return self.predictor.forecast(hist, brand, model, horizon)

    def predict_and_store(self, db: Session, brand: str, model: str, horizon: int) -> tuple[str, list[ForecastPoint]]:
        points = self.forecast(db, brand, model, horizon)
        request_id = str(uuid.uuid4())
        db.add_all([
            Prediction(request_id=request_id, model_version=self.predictor.version,
                       data_origin=self.source.data_origin, brand=p.brand, model=p.model,
                       origin_period=date.fromisoformat(p.origin_period),
                       target_period=date.fromisoformat(p.target_period), horizon=p.horizon,
                       predicted_units=p.predicted_units, lower_80=p.lower_80, upper_80=p.upper_80)
            for p in points
        ])
        db.add(AuditLog(event="prediction", detail={"request_id": request_id, "brand": brand, "model": model,
                                                    "horizon": horizon}))
        db.commit()
        return request_id, points

    def metrics(self) -> tuple[dict, list[dict]]:
        vdir = self.source.models_dir / self.predictor.version
        metrics = json.loads((vdir / "metrics.json").read_text(encoding="utf-8"))
        comp = pd.read_csv(vdir / "backtest_comparison.csv")
        best = comp.sort_values("wape").groupby("algorithm", as_index=False).first().sort_values("wape")
        cols = ["algorithm", "is_baseline", "wape", "mae", "rmse", "smape", "wape_fold_std", "params"]
        return metrics, best[cols].to_dict(orient="records")

    def data_context(self) -> dict:
        return {"data_origin": self.source.data_origin, "is_real_data": self.source.is_real_data,
                "disclaimer": None if self.source.is_real_data else DISCLAIMER_SYNTHETIC}
