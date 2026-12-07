"""Origen nacional (MX_NATIONAL_TRADE): ETL de comercio exterior, entrenamiento, API y dashboard nacional.

Las pruebas usan un CSV con el MISMO formato que el descargado de UN Comtrade, escrito en un directorio temporal
con valores de prueba; no leen ni modifican data/.
"""

from __future__ import annotations

import dataclasses
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ml.config import NATIONAL_BRAND, NATIONAL_MODEL, SOURCES
from ml.etl.mx_national import RAW_FILE, NationalDataError, build_national, run_national_etl
from ml.etl.pipeline import Lineage
from tests.conftest import FAST_SEARCH, TEST_API_KEY

ROOT = Path(__file__).resolve().parents[1]


def comtrade_frame(start="2019-01", end="2023-12", seed=3) -> pd.DataFrame:
    """Filas con el formato de Comtrade: 851712 hasta 2022 y 851713/851714 desde 2023."""
    rng = np.random.default_rng(seed)
    rows = []
    for i, p in enumerate(pd.period_range(start, end, freq="M")):
        base = 2_000_000 + 30_000 * i + 300_000 * np.sin(2 * np.pi * p.month / 12) + rng.normal(0, 50_000)
        codes = [(851712, 1.0)] if p.year <= 2022 else [(851713, 0.98), (851714, 0.02)]
        for code, share in codes:
            rows.append({"period": p.strftime("%Y%m"), "flowCode": "M", "cmdCode": code,
                         "primaryValue": base * share * 240.0, "qty": round(base * share), "qtyUnitCode": 5,
                         "netWgt": None})
            rows.append({"period": p.strftime("%Y%m"), "flowCode": "X", "cmdCode": code,
                         "primaryValue": 20_000 * share * 300.0, "qty": round(20_000 * share), "qtyUnitCode": 5,
                         "netWgt": None})
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def mx_source(tmp_path_factory):
    work = tmp_path_factory.mktemp("mx")
    raw = work / "raw"
    raw.mkdir()
    comtrade_frame().to_csv(raw / RAW_FILE, index=False)
    return dataclasses.replace(SOURCES["mx"], raw_dir=raw, data_root=work / "data", models_root=work / "models")


def _lineage():
    return Lineage(source="mx", data_origin="MX_NATIONAL_TRADE")


def test_net_units_and_code_change():
    raw = comtrade_frame("2022-11", "2023-02")
    raw["period"] = raw["period"].astype(str)
    detail, monthly, quality = build_national(raw, _lineage())
    assert len(monthly) == 4
    # 2023 suma 851713 + 851714; el neto es importaciones − exportaciones.
    jan = detail[detail["period"] == "2023-01-01"].iloc[0]
    exp_imp = raw[(raw["period"] == "202301") & (raw["flowCode"] == "M")]["qty"].sum()
    exp_exp = raw[(raw["period"] == "202301") & (raw["flowCode"] == "X")]["qty"].sum()
    assert jan["net_units"] == exp_imp - exp_exp
    assert set(monthly["brand"]) == {NATIONAL_BRAND} and set(monthly["model"]) == {NATIONAL_MODEL}
    assert quality["codes_by_period"]["851712"]["hasta"] == "2022-12"
    assert quality["codes_by_period"]["851713"]["desde"] == "2023-01"


def test_gap_is_rejected_not_invented():
    raw = comtrade_frame("2020-01", "2020-06")
    raw = raw[raw["period"] != "202003"]
    with pytest.raises(NationalDataError, match="Huecos"):
        build_national(raw, _lineage())


def test_wrong_quantity_unit_is_rejected():
    raw = comtrade_frame("2020-01", "2020-03")
    raw.loc[0, "qtyUnitCode"] = 8  # kilogramos
    with pytest.raises(NationalDataError, match="unidad"):
        build_national(raw, _lineage())


def test_alternate_quantity_field_is_used_and_reported():
    raw = comtrade_frame("2020-01", "2020-03")
    raw["altQty"], raw["altQtyUnitCode"] = raw["qty"], 5
    i = raw.index[(raw["flowCode"] == "X") & (raw["period"] == "202002")][0]
    expected = raw.loc[i, "qty"]
    raw.loc[i, ["qty", "qtyUnitCode"]] = [0, -1]  # como en Comtrade: cantidad solo en el campo alterno
    detail, _, quality = build_national(raw, _lineage())
    assert detail.loc[detail["period"] == "2020-02-01", "exports_units"].iat[0] == expected
    assert len(quality["qty_from_alt_field"]) == 1


def test_negative_net_is_rejected():
    raw = comtrade_frame("2020-01", "2020-03")
    raw.loc[(raw["flowCode"] == "X") & (raw["period"] == "202002"), "qty"] = 10_000_000
    with pytest.raises(NationalDataError, match="exportaciones mayores"):
        build_national(raw, _lineage())


def test_etl_writes_curated_and_trains(mx_source):
    from ml.training.train import train

    res = run_national_etl(mx_source)
    assert (mx_source.curated_dir / "monthly_sales.parquet").exists()
    assert (mx_source.processed_dir / "national_monthly_detail.csv").exists()
    assert res.quality["is_real_data"] is True and res.quality["n_months"] == 60
    out = train(res.monthly, mx_source, res.data_version, use_mlflow=False, search=FAST_SEARCH)
    assert out["metadata"]["data_origin"] == "MX_NATIONAL_TRADE"
    assert np.isfinite(out["metrics"]["test"]["wape"])


@pytest.fixture(scope="module")
def mx_client(mx_source, tmp_path_factory):
    from ml.etl.pipeline import load_curated
    from ml.training.train import train

    if not (mx_source.curated_dir / "monthly_sales.parquet").exists():
        res = run_national_etl(mx_source)
        train(res.monthly, mx_source, res.data_version, use_mlflow=False, search=FAST_SEARCH)
    if not (mx_source.models_dir / "latest.json").exists():
        monthly = load_curated(mx_source)
        train(monthly, mx_source, "test", use_mlflow=False, search=FAST_SEARCH)

    saved = {k: os.environ.get(k) for k in ("DATABASE_URL", "API_KEY", "APP_ENV", "DATA_SOURCE")}
    db_path = tmp_path_factory.mktemp("mxdb") / "api_mx.db"
    os.environ.update({"DATABASE_URL": f"sqlite:///{db_path.as_posix()}", "API_KEY": TEST_API_KEY,
                       "APP_ENV": "test", "DATA_SOURCE": "mx"})
    from backend.app.core.config import get_settings
    from backend.app.database import session as dbs

    def reset_caches():
        get_settings.cache_clear()
        dbs.get_engine.cache_clear()
        dbs.get_sessionmaker.cache_clear()

    reset_caches()
    from backend.app.models import orm  # noqa: F401
    from backend.app.services.data_loader import load_monthly_sales, register_model_version

    dbs.Base.metadata.create_all(dbs.get_engine())
    with dbs.get_sessionmaker()() as db:
        load_monthly_sales(db, load_curated(mx_source), mx_source)
        register_model_version(db, mx_source)

    from fastapi.testclient import TestClient

    from backend.app.main import create_app
    from backend.app.services.forecast_service import ForecastService

    app = create_app()
    with TestClient(app) as client:
        app.state.forecast_service = ForecastService(mx_source)
        yield client
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    reset_caches()


def test_api_marks_national_data_as_real(mx_client):
    h = mx_client.get("/health").json()
    assert h["data"]["data_origin"] == "MX_NATIONAL_TRADE" and h["data"]["is_real_data"] is True
    info = mx_client.get("/model-info").json()
    assert any("no ventas al consumidor" in lim for lim in info["limitations"])
    r = mx_client.post("/predictions", headers={"X-API-Key": TEST_API_KEY},
                       json={"brand": NATIONAL_BRAND, "model": NATIONAL_MODEL, "horizon": 3})
    assert r.status_code == 201, r.text
    assert len(r.json()["forecast"]) == 3


class _Resp:
    def __init__(self, r):
        self.status_code, self._r, self.text = r.status_code, r, r.text

    def json(self):
        return self._r.json()


NATIONAL_PAGES = sorted((ROOT / "frontend" / "views" / "national").glob("*.py")) + [
    ROOT / "frontend" / "views" / "4_Pronóstico.py", ROOT / "frontend" / "views" / "5_Evaluación_del_modelo.py"]


@pytest.mark.parametrize("page", NATIONAL_PAGES, ids=lambda p: p.stem)
def test_national_pages_render(mx_client, monkeypatch, page):
    from streamlit.testing.v1 import AppTest

    import frontend.components.api_client as client

    def fake_request(method, url, headers=None, timeout=None, **kw):
        return _Resp(mx_client.request(method, url.replace(client.API_BASE_URL, ""), headers=headers, **kw))

    monkeypatch.setattr(client.requests, "request", fake_request)
    client.get.clear()
    at = AppTest.from_file(str(page), default_timeout=90).run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("importaciones netas" in c.value for c in at.caption)  # etiqueta de datos reales nacionales
    assert not any("demostración" in c.value.lower() for c in at.caption)
    if page.stem == "4_Pronóstico":
        at.button[0].click().run()
        assert not at.exception and not at.error
        assert len(at.metric) == 3
