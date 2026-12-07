"""Modelo de datos relacional (SQLAlchemy 2.0 ORM).

Todas las tablas con datos de venta o predicción llevan ``data_origin`` para no mezclar datos
sintéticos de demostración con ventas POS reales. Los envíos de mercado viven en su propia tabla.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Brand(Base):
    __tablename__ = "brands"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    models: Mapped[list[PhoneModel]] = relationship(back_populates="brand")


class PhoneModel(Base):
    __tablename__ = "phone_models"
    __table_args__ = (UniqueConstraint("brand_id", "name", name="uq_model_brand_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(120))
    segment: Mapped[str | None] = mapped_column(String(30))
    brand: Mapped[Brand] = relationship(back_populates="models")


class MonthlySales(Base):
    """Serie agregada mensual (capa curated) por origen de datos."""
    __tablename__ = "monthly_sales"
    __table_args__ = (
        UniqueConstraint("data_origin", "period", "model_id", name="uq_sales_origin_period_model"),
        Index("ix_sales_origin_period", "data_origin", "period"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    data_origin: Mapped[str] = mapped_column(String(30))
    period: Mapped[date] = mapped_column(Date)
    model_id: Mapped[int] = mapped_column(ForeignKey("phone_models.id", ondelete="CASCADE"))
    units: Mapped[int] = mapped_column(Integer)
    n_transactions: Mapped[int] = mapped_column(Integer)
    revenue: Mapped[float] = mapped_column(Float)
    avg_price: Mapped[float | None] = mapped_column(Float)
    promo_share: Mapped[float] = mapped_column(Float, default=0.0)
    phone_model: Mapped[PhoneModel] = relationship()


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(String(120), unique=True)
    data_origin: Mapped[str] = mapped_column(String(30))
    is_real_data: Mapped[bool] = mapped_column(Boolean)
    algorithm: Mapped[str] = mapped_column(String(60))
    params: Mapped[dict] = mapped_column(JSON)
    data_version: Mapped[str] = mapped_column(String(64))
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    artifact_path: Mapped[str] = mapped_column(String(300))
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    metrics: Mapped[list[ModelMetric]] = relationship(back_populates="model_version", cascade="all, delete-orphan")


class ModelMetric(Base):
    __tablename__ = "model_metrics"
    id: Mapped[int] = mapped_column(primary_key=True)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id", ondelete="CASCADE"))
    split: Mapped[str] = mapped_column(String(30))  # backtest | test | test_baseline
    name: Mapped[str] = mapped_column(String(40))
    value: Mapped[float | None] = mapped_column(Float)
    model_version: Mapped[ModelVersion] = relationship(back_populates="metrics")


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (Index("ix_pred_brand_model", "brand", "model"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    request_id: Mapped[str] = mapped_column(String(36), index=True)
    model_version: Mapped[str] = mapped_column(String(120))
    data_origin: Mapped[str] = mapped_column(String(30))
    brand: Mapped[str] = mapped_column(String(60))
    model: Mapped[str] = mapped_column(String(120))
    origin_period: Mapped[date] = mapped_column(Date)
    target_period: Mapped[date] = mapped_column(Date)
    horizon: Mapped[int] = mapped_column(Integer)
    predicted_units: Mapped[float] = mapped_column(Float)
    lower_80: Mapped[float] = mapped_column(Float)
    upper_80: Mapped[float] = mapped_column(Float)


class MarketShipment(Base):
    """Envíos de fabricantes (contexto de mercado). NO son ventas al consumidor."""
    __tablename__ = "market_shipments"
    __table_args__ = (UniqueConstraint("source", "region", "period", "brand", name="uq_market_row"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    data_type: Mapped[str] = mapped_column(String(30), default="MARKET_SHIPMENTS")
    source: Mapped[str] = mapped_column(String(120))
    source_url: Mapped[str] = mapped_column(String(400))
    region: Mapped[str] = mapped_column(String(60))
    period: Mapped[str] = mapped_column(String(10))
    year: Mapped[int] = mapped_column(Integer)
    quarter: Mapped[int] = mapped_column(Integer)
    brand: Mapped[str] = mapped_column(String(60))
    shipments_millions: Mapped[float] = mapped_column(Float)
    share_pct: Mapped[float | None] = mapped_column(Float)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    event: Mapped[str] = mapped_column(String(60))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
