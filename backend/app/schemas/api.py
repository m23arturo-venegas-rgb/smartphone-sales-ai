"""Esquemas Pydantic de entrada y salida de la API."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DataContext(BaseModel):
    """Se incluye en cada respuesta con datos para dejar explícito su origen."""
    data_origin: str
    is_real_data: bool
    disclaimer: str | None = None


class HealthOut(BaseModel):
    status: str
    app_env: str
    database: str
    model_loaded: bool
    model_version: str | None
    data: DataContext


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    n_models: int


class PhoneModelOut(BaseModel):
    id: int
    brand: str
    name: str
    segment: str | None
    first_period: date | None
    last_period: date | None
    is_active: bool = Field(description="Tiene ventas en el último mes disponible (pronosticable)")


class SalesPoint(BaseModel):
    period: date
    brand: str
    model: str
    units: int
    revenue: float
    avg_price: float | None
    n_transactions: int


class SalesOut(BaseModel):
    data: DataContext
    total: int
    items: list[SalesPoint]


class PredictionRequest(BaseModel):
    brand: str = Field(..., min_length=1, max_length=60, examples=["Samsung"])
    model: str = Field(..., min_length=1, max_length=120, examples=["Galaxy A15"])
    horizon: int = Field(3, ge=1, le=3, description="Meses a pronosticar (1–3)")

    @field_validator("brand", "model")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("no puede estar vacío")
        return v


class ForecastPointOut(BaseModel):
    target_period: date
    horizon: int
    predicted_units: float
    lower_80: float
    upper_80: float


class PredictionOut(BaseModel):
    request_id: str
    data: DataContext
    model_version: str
    brand: str
    model: str
    origin_period: date
    forecast: list[ForecastPointOut]
    uncertainty_note: str


class PredictionRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    request_id: str
    model_version: str
    data_origin: str
    brand: str
    model: str
    origin_period: date
    target_period: date
    horizon: int
    predicted_units: float
    lower_80: float
    upper_80: float


class PredictionHistoryOut(BaseModel):
    total: int
    items: list[PredictionRecord]


class MetricsOut(BaseModel):
    data: DataContext
    model_version: str
    selection_metric: str
    backtest_best: dict
    test: dict
    test_best_baseline: dict
    improvement_vs_baseline_wape_pct: float | None
    test_by_horizon: list[dict]
    test_by_brand: list[dict]
    residuals_test: dict
    permutation_importance_test_mae: dict
    backtest_comparison: list[dict]


class ModelInfoOut(BaseModel):
    data: DataContext
    version: str
    algorithm: str
    params: dict
    trained_at: str
    data_version: str
    features: list[str]
    max_horizon: int
    strategy: str
    history: dict
    split: dict
    interval: dict
    limitations: list[str]


class MarketRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    source: str
    source_url: str
    region: str
    period: str
    brand: str
    shipments_millions: float
    share_pct: float | None


class MarketOut(BaseModel):
    data_type: str = "MARKET_SHIPMENTS"
    note: str
    available: bool
    items: list[MarketRow]


class InventoryRequest(PredictionRequest):
    stock_on_hand: int = Field(..., ge=0, le=100_000, description="Existencias actuales (unidades)")
    lead_time_months: int = Field(1, ge=1, le=3, description="Plazo de reabastecimiento en meses")


class InventoryOut(BaseModel):
    data: DataContext
    model_version: str
    brand: str
    model: str
    forecast: list[ForecastPointOut]
    expected_demand_lead_time: float
    protective_demand_lead_time: float
    stock_on_hand: int
    suggested_order_units: int
    months_of_coverage: float | None
    method: str
    caveat: str
