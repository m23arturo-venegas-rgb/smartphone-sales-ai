"""Carga de la capa curated y de los metadatos del modelo hacia la base de datos (idempotente)."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from backend.app.models.orm import AuditLog, Brand, MarketShipment, ModelMetric, ModelVersion, MonthlySales, PhoneModel
from ml.config import DataSource

logger = logging.getLogger(__name__)


def _get_or_create_brand(db: Session, name: str, cache: dict) -> Brand:
    if name in cache:
        return cache[name]
    brand = db.scalar(select(Brand).where(Brand.name == name))
    if brand is None:
        brand = Brand(name=name)
        db.add(brand)
        db.flush()
    cache[name] = brand
    return brand


def load_monthly_sales(db: Session, monthly: pd.DataFrame, source: DataSource) -> int:
    """Reemplaza las ventas mensuales de ESTE origen (no toca otros orígenes)."""
    db.execute(delete(MonthlySales).where(MonthlySales.data_origin == source.data_origin))
    brands: dict[str, Brand] = {}
    models: dict[tuple[str, str], PhoneModel] = {}
    for (b, m), seg in monthly.groupby(["brand", "model"])["segment"].first().items():
        brand = _get_or_create_brand(db, b, brands)
        pm = db.scalar(select(PhoneModel).where(PhoneModel.brand_id == brand.id, PhoneModel.name == m))
        if pm is None:
            pm = PhoneModel(brand_id=brand.id, name=m, segment=None if pd.isna(seg) else str(seg))
            db.add(pm)
            db.flush()
        models[(b, m)] = pm
    rows = [
        MonthlySales(
            data_origin=source.data_origin, period=pd.Timestamp(r.period).date(),
            model_id=models[(r.brand, r.model)].id, units=int(r.units), n_transactions=int(r.n_transactions),
            revenue=float(r.revenue), avg_price=None if pd.isna(r.avg_price) else float(r.avg_price),
            promo_share=float(r.promo_share),
        )
        for r in monthly.itertuples()
    ]
    db.add_all(rows)
    db.add(AuditLog(event="load_monthly_sales", detail={"data_origin": source.data_origin, "rows": len(rows)}))
    db.commit()
    logger.info("Cargadas %d filas mensuales (%s)", len(rows), source.data_origin)
    return len(rows)


def register_model_version(db: Session, source: DataSource) -> ModelVersion | None:
    pointer = source.models_dir / "latest.json"
    if not pointer.exists():
        logger.warning("Sin modelo entrenado para %s", source.key)
        return None
    latest = json.loads(pointer.read_text(encoding="utf-8"))
    vdir = source.models_dir / Path(latest["path"]).parent
    meta = json.loads((vdir / "metadata.json").read_text(encoding="utf-8"))
    metrics = json.loads((vdir / "metrics.json").read_text(encoding="utf-8"))
    mv = db.scalar(select(ModelVersion).where(ModelVersion.version == meta["version"]))
    if mv is None:
        mv = ModelVersion(
            version=meta["version"], data_origin=meta["data_origin"], is_real_data=meta["is_real_data"],
            algorithm=meta["algorithm"], params=meta["params"], data_version=meta["data_version"],
            trained_at=datetime.fromisoformat(meta["trained_at"]), artifact_path=latest["path"],
        )
        for split, block in (("backtest", metrics["backtest_best"]), ("test", metrics["test"]),
                             ("test_baseline", metrics["test_best_baseline"])):
            for name, value in block.items():
                if isinstance(value, (int, float)):
                    mv.metrics.append(ModelMetric(split=split, name=name,
                                                  value=None if value != value else float(value)))
        db.add(mv)
        db.flush()
    db.execute(update(ModelVersion).where(ModelVersion.data_origin == meta["data_origin"])
               .values(is_active=False))
    mv.is_active = True
    db.add(AuditLog(event="activate_model_version", detail={"version": mv.version}))
    db.commit()
    return mv


def load_market_context(db: Session, df: pd.DataFrame) -> int:
    db.execute(delete(MarketShipment))
    db.add_all([
        MarketShipment(source=r.source, source_url=r.source_url, region=r.region, period=r.period,
                       year=int(r.year), quarter=int(r.quarter), brand=r.brand,
                       shipments_millions=float(r.shipments_millions),
                       share_pct=None if pd.isna(r.share_pct) else float(r.share_pct))
        for r in df.itertuples()
    ])
    db.add(AuditLog(event="load_market_context", detail={"rows": int(len(df))}))
    db.commit()
    return int(len(df))
