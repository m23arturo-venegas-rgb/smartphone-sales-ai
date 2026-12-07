"""Aplicación FastAPI de SmartphoneSales AI.

Ejecutar: uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
Documentación interactiva: /docs
"""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.routes import router
from backend.app.core.config import get_settings
from backend.app.core.logging import setup_logging
from backend.app.services.forecast_service import ForecastService
from ml.config import get_source

logger = logging.getLogger("smartphone_sales.api")


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        service = ForecastService(get_source(settings.data_source))
        app.state.forecast_service = service
        logger.info("Inicio API env=%s origen=%s db=%s modelo_cargado=%s", settings.app_env,
                    service.source.data_origin, settings.safe_database_url, service.is_loaded())
        yield

    app = FastAPI(
        title="SmartphoneSales AI API",
        version="0.1.0",
        description=("API de análisis y pronóstico de ventas de smartphones. Cada respuesta indica el origen de "
                     "los datos (`data_origin`) y si son reales (`is_real_data`). Los endpoints POST requieren "
                     "el encabezado `X-API-Key`."),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url=None,
    )
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type", "X-API-Key"])

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        rid = str(uuid.uuid4())[:8]
        t0 = time.perf_counter()
        response = await call_next(request)
        logger.info("%s %s %s %d %.1fms", rid, request.method, request.url.path, response.status_code,
                    1000 * (time.perf_counter() - t0))
        response.headers["X-Request-ID"] = rid
        return response

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        logger.exception("Error no controlado en %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Error interno del servidor"})

    app.include_router(router)
    return app


app = create_app()
