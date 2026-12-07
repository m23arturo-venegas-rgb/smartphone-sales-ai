"""Fixtures compartidas. Todo se escribe en directorios temporales: las pruebas no tocan data/ ni models/."""

from __future__ import annotations

import dataclasses
import os
from pathlib import Path

import pandas as pd
import pytest

from ml.config import SOURCES
from ml.etl.pipeline import run_etl
from ml.etl.synthetic import write_synthetic_dataset
from ml.training.train import train

TEST_API_KEY = "test-key-0123456789-abcdefghijklmnop"
FAST_SEARCH = [
    ("naive_last", {}), ("seasonal_naive", {}), ("moving_average_3", {}),
    ("hist_gradient_boosting", {"learning_rate": 0.1, "max_leaf_nodes": 15, "max_iter": 80, "log_target": True}),
]


@pytest.fixture(scope="session")
def workdir(tmp_path_factory) -> Path:
    return tmp_path_factory.mktemp("ssai")


@pytest.fixture(scope="session")
def demo_source(workdir):
    raw = workdir / "raw_demo"
    write_synthetic_dataset(raw, start="2022-01", end="2025-12", seed=7)
    return dataclasses.replace(SOURCES["demo"], raw_dir=raw, data_root=workdir / "data", models_root=workdir / "models")


@pytest.fixture(scope="session")
def etl_result(demo_source):
    return run_etl(demo_source)


@pytest.fixture(scope="session")
def monthly(etl_result) -> pd.DataFrame:
    return etl_result.monthly


@pytest.fixture(scope="session")
def trained(demo_source, monthly, etl_result):
    return train(monthly, demo_source, etl_result.data_version, use_mlflow=False, search=FAST_SEARCH)


@pytest.fixture(scope="session")
def api_client(workdir, demo_source, monthly, trained):
    """Cliente FastAPI contra una BD SQLite temporal con datos y modelo de prueba."""
    os.environ.update({"DATABASE_URL": f"sqlite:///{(workdir / 'api.db').as_posix()}", "API_KEY": TEST_API_KEY,
                       "APP_ENV": "test", "DATA_SOURCE": "demo"})
    from backend.app.core.config import get_settings
    from backend.app.database import session as dbs

    get_settings.cache_clear()
    dbs.get_engine.cache_clear()
    dbs.get_sessionmaker.cache_clear()
    from backend.app.models import orm  # noqa: F401
    from backend.app.services.data_loader import load_monthly_sales, register_model_version

    dbs.Base.metadata.create_all(dbs.get_engine())
    with dbs.get_sessionmaker()() as db:
        load_monthly_sales(db, monthly, demo_source)
        register_model_version(db, demo_source)

    from fastapi.testclient import TestClient

    from backend.app.main import create_app
    from backend.app.services.forecast_service import ForecastService

    app = create_app()
    with TestClient(app) as client:
        app.state.forecast_service = ForecastService(demo_source)
        yield client
