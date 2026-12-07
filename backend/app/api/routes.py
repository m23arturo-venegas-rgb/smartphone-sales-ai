"""Endpoints REST de SmartphoneSales AI."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.core.security import require_api_key
from backend.app.database.session import check_connection, get_db, get_engine
from backend.app.models.orm import Brand, MarketShipment, MonthlySales, PhoneModel, Prediction
from backend.app.schemas.api import (
    BrandOut,
    DataContext,
    ForecastPointOut,
    HealthOut,
    InventoryOut,
    InventoryRequest,
    MarketOut,
    MarketRow,
    MetricsOut,
    ModelInfoOut,
    PhoneModelOut,
    PredictionHistoryOut,
    PredictionOut,
    PredictionRecord,
    PredictionRequest,
    SalesOut,
    SalesPoint,
)
from backend.app.services.forecast_service import DiscontinuedSeriesError, ForecastService, SeriesNotFoundError
from ml.inference.predictor import ModelNotAvailableError, reorder_plan

router = APIRouter()

UNCERTAINTY_NOTE = ("Intervalo del 80 % estimado con residuos de validación temporal. La incertidumbre crece con el "
                    "horizonte; revisa la cobertura real en GET /metrics.")


def get_service(request: Request) -> ForecastService:
    return request.app.state.forecast_service


def _model_or_503(service: ForecastService):
    try:
        return service.predictor
    except ModelNotAvailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc


def _origin(service: ForecastService) -> str:
    return service.source.data_origin


@router.get("/health", response_model=HealthOut, tags=["sistema"])
def health(service: ForecastService = Depends(get_service), settings: Settings = Depends(get_settings)):
    try:
        check_connection(get_engine())
        db_status = "ok"
    except Exception:  # noqa: BLE001 - no exponer detalles internos
        db_status = "error"
    loaded = service.is_loaded()
    return HealthOut(status="ok" if db_status == "ok" else "degraded", app_env=settings.app_env,
                     database=db_status, model_loaded=loaded,
                     model_version=service.predictor.version if loaded else None,
                     data=DataContext(**service.data_context()))


@router.get("/brands", response_model=list[BrandOut], tags=["catálogo"])
def brands(db: Session = Depends(get_db), service: ForecastService = Depends(get_service)):
    stmt = (select(Brand.id, Brand.name, func.count(func.distinct(PhoneModel.id)).label("n_models"))
            .join(PhoneModel, PhoneModel.brand_id == Brand.id)
            .join(MonthlySales, MonthlySales.model_id == PhoneModel.id)
            .where(MonthlySales.data_origin == _origin(service))
            .group_by(Brand.id, Brand.name).order_by(Brand.name))
    return [BrandOut(id=r.id, name=r.name, n_models=r.n_models) for r in db.execute(stmt)]


@router.get("/models", response_model=list[PhoneModelOut], tags=["catálogo"])
def models(brand: str | None = Query(None, max_length=60), db: Session = Depends(get_db),
           service: ForecastService = Depends(get_service)):
    stmt = (select(PhoneModel.id, Brand.name.label("brand"), PhoneModel.name, PhoneModel.segment,
                   func.min(MonthlySales.period).label("first"), func.max(MonthlySales.period).label("last"))
            .join(Brand, PhoneModel.brand_id == Brand.id)
            .join(MonthlySales, MonthlySales.model_id == PhoneModel.id)
            .where(MonthlySales.data_origin == _origin(service))
            .group_by(PhoneModel.id, Brand.name, PhoneModel.name, PhoneModel.segment)
            .order_by(Brand.name, PhoneModel.name))
    if brand:
        stmt = stmt.where(Brand.name == brand)
    last_global = db.scalar(select(func.max(MonthlySales.period)).where(MonthlySales.data_origin == _origin(service)))
    return [PhoneModelOut(id=r.id, brand=r.brand, name=r.name, segment=r.segment, first_period=r.first,
                          last_period=r.last, is_active=r.last == last_global) for r in db.execute(stmt)]


@router.get("/sales", response_model=SalesOut, tags=["histórico"])
def sales(brand: str | None = Query(None, max_length=60), model: str | None = Query(None, max_length=120),
          start: date | None = None, end: date | None = None,
          limit: int = Query(5000, ge=1, le=20000), offset: int = Query(0, ge=0),
          db: Session = Depends(get_db), service: ForecastService = Depends(get_service)):
    if start and end and start > end:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "start debe ser anterior o igual a end")
    base = (select(MonthlySales.period, Brand.name.label("brand"), PhoneModel.name.label("model"),
                   MonthlySales.units, MonthlySales.revenue, MonthlySales.avg_price, MonthlySales.n_transactions)
            .join(PhoneModel, MonthlySales.model_id == PhoneModel.id).join(Brand, PhoneModel.brand_id == Brand.id)
            .where(MonthlySales.data_origin == _origin(service)))
    if brand:
        base = base.where(Brand.name == brand)
    if model:
        base = base.where(PhoneModel.name == model)
    if start:
        base = base.where(MonthlySales.period >= start)
    if end:
        base = base.where(MonthlySales.period <= end)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(base.order_by(MonthlySales.period, Brand.name, PhoneModel.name).limit(limit).offset(offset))
    return SalesOut(data=DataContext(**service.data_context()), total=total,
                    items=[SalesPoint(**r._mapping) for r in rows])


@router.post("/predictions", response_model=PredictionOut, status_code=201, tags=["pronóstico"],
             dependencies=[Depends(require_api_key)])
def create_prediction(req: PredictionRequest, db: Session = Depends(get_db),
                      service: ForecastService = Depends(get_service)):
    _model_or_503(service)
    try:
        request_id, points = service.predict_and_store(db, req.brand, req.model, req.horizon)
    except SeriesNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except DiscontinuedSeriesError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    return PredictionOut(
        request_id=request_id, data=DataContext(**service.data_context()), model_version=service.predictor.version,
        brand=req.brand, model=req.model, origin_period=points[0].origin_period,
        forecast=[ForecastPointOut(target_period=p.target_period, horizon=p.horizon,
                                   predicted_units=p.predicted_units, lower_80=p.lower_80, upper_80=p.upper_80)
                  for p in points],
        uncertainty_note=UNCERTAINTY_NOTE)


@router.get("/predictions", response_model=PredictionHistoryOut, tags=["pronóstico"])
def list_predictions(brand: str | None = Query(None, max_length=60), model: str | None = Query(None, max_length=120),
                     limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0),
                     db: Session = Depends(get_db), service: ForecastService = Depends(get_service)):
    stmt = select(Prediction).where(Prediction.data_origin == _origin(service))
    if brand:
        stmt = stmt.where(Prediction.brand == brand)
    if model:
        stmt = stmt.where(Prediction.model == model)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Prediction.created_at.desc(), Prediction.horizon).limit(limit).offset(offset))
    return PredictionHistoryOut(total=total, items=[PredictionRecord.model_validate(r) for r in rows])


@router.get("/metrics", response_model=MetricsOut, tags=["modelo"])
def metrics(service: ForecastService = Depends(get_service)):
    predictor = _model_or_503(service)
    m, comparison = service.metrics()
    return MetricsOut(data=DataContext(**service.data_context()), model_version=predictor.version,
                      backtest_comparison=comparison, **m)


@router.get("/model-info", response_model=ModelInfoOut, tags=["modelo"])
def model_info(service: ForecastService = Depends(get_service)):
    md = _model_or_503(service).metadata
    if md["data_origin"] == "MX_NATIONAL_TRADE":
        limitations = [
            f"Horizonte máximo: {md['max_horizon']} meses (pronóstico directo).",
            "Pronostica importaciones netas de teléfonos móviles (oferta que entra al país, sell-in), no ventas "
            "al consumidor: el inventario en tránsito o en almacén separa ambos números.",
            "Serie nacional total: no hay datos públicos reales por marca ni por modelo.",
            "Fuente: UN Comtrade (datos aduanales que México reporta); los meses recientes pueden revisarse.",
            "No incorpora variables externas (tipo de cambio, aranceles, lanzamientos, macroeconomía).",
        ]
    else:
        limitations = [
            f"Horizonte máximo: {md['max_horizon']} meses (pronóstico directo).",
            "Solo pronostica modelos con histórico; no estima lanzamientos nuevos sin ventas previas.",
            "No incorpora variables externas (macroeconomía, competencia, inventario disponible).",
            "Si hubo faltantes de inventario, las ventas registradas subestiman la demanda real.",
        ]
    if not md["is_real_data"]:
        limitations.insert(0, "Entrenado con datos SINTÉTICOS: las métricas no representan desempeño real.")
    return ModelInfoOut(data=DataContext(**service.data_context()), limitations=limitations,
                        **{k: md[k] for k in ("version", "algorithm", "params", "trained_at", "data_version",
                                              "features", "max_horizon", "strategy", "history", "split",
                                              "interval")})


@router.get("/market-context", response_model=MarketOut, tags=["contexto de mercado"])
def market_context(brand: str | None = Query(None, max_length=60), db: Session = Depends(get_db)):
    stmt = select(MarketShipment).order_by(MarketShipment.source, MarketShipment.period, MarketShipment.brand)
    if brand:
        stmt = stmt.where(MarketShipment.brand == brand)
    rows = list(db.scalars(stmt))
    return MarketOut(
        available=bool(rows),
        note=("Envíos de fabricantes (shipments) por trimestre: NO son ventas al consumidor y no se mezclan con "
              "las series de venta." if rows else
              "Sin datos de contexto de mercado cargados. Ver data/market_context/README.md."),
        items=[MarketRow.model_validate(r) for r in rows])


@router.post("/inventory/plan", response_model=InventoryOut, tags=["inventario"],
             dependencies=[Depends(require_api_key)])
def inventory_plan(req: InventoryRequest, db: Session = Depends(get_db),
                   service: ForecastService = Depends(get_service)):
    _model_or_503(service)
    try:
        points = service.forecast(db, req.brand, req.model, max(req.horizon, req.lead_time_months))
        plan = reorder_plan(points, req.stock_on_hand, req.lead_time_months)
    except SeriesNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except DiscontinuedSeriesError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    return InventoryOut(
        data=DataContext(**service.data_context()), model_version=service.predictor.version, brand=req.brand,
        model=req.model, **plan,
        forecast=[ForecastPointOut(target_period=p.target_period, horizon=p.horizon,
                                   predicted_units=p.predicted_units, lower_80=p.lower_80, upper_80=p.upper_80)
                  for p in points],
        caveat=("Apoyo orientativo calculado con las existencias y el plazo que captura el usuario. No considera "
                "pedidos en tránsito, mínimos de compra ni costos; requiere validación del comercio."))
