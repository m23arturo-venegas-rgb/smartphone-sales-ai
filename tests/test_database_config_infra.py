import dataclasses
import io
import logging

import boto3
import numpy as np
import pandas as pd
import pytest
from botocore.stub import Stubber
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.core.logging import RedactingFilter, redact
from backend.app.database.session import Base, check_connection, make_engine
from backend.app.models.orm import Brand, MonthlySales
from backend.app.services.data_loader import load_monthly_sales
from infrastructure.aws.s3_storage import bucket_security_status, plan_uploads
from ml.config import SOURCES
from ml.etl.market_context import MarketContextError, load_market_context, normalize_period
from ml.monitoring.drift import drift_report, psi


# ------------------------------------------------------------------ base de datos
@pytest.fixture()
def db(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 't.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def test_connection(tmp_path):
    assert check_connection(make_engine(f"sqlite:///{(tmp_path / 'c.db').as_posix()}"))


def test_unique_brand_constraint(db):
    db.add_all([Brand(name="Apple"), Brand(name="Apple")])
    with pytest.raises(IntegrityError):
        db.commit()


def test_load_is_idempotent_and_origins_are_separated(db, monthly, demo_source):
    n1 = load_monthly_sales(db, monthly, demo_source)
    n2 = load_monthly_sales(db, monthly, demo_source)
    pos = dataclasses.replace(SOURCES["pos"], data_root=demo_source.data_root)
    sub = monthly[monthly["brand"] == "Apple"]
    load_monthly_sales(db, sub, pos)
    count = lambda origin: db.scalar(select(func.count()).where(MonthlySales.data_origin == origin))  # noqa: E731
    assert n1 == n2 == count("SYNTHETIC_DEMO")
    assert count("POS_REAL") == len(sub)
    load_monthly_sales(db, monthly, demo_source)  # recargar demo no borra POS
    assert count("POS_REAL") == len(sub)


# ------------------------------------------------------------------ configuración y seguridad
def test_production_rejects_insecure_settings():
    with pytest.raises(ValidationError, match="API_KEY"):
        Settings(app_env="production", api_key="CAMBIAR_POR_UNA_CLAVE_ALEATORIA",
                 database_url="postgresql+psycopg://u:p@h/db", _env_file=None)
    with pytest.raises(ValidationError, match="PostgreSQL"):
        Settings(app_env="production", api_key="x" * 32, database_url="sqlite:///x.db", _env_file=None)
    with pytest.raises(ValidationError):
        Settings(data_source="otro", _env_file=None)
    ok = Settings(app_env="production", api_key="x" * 32, database_url="postgresql+psycopg://u:secreto@h/db",
                  _env_file=None)
    assert "secreto" not in ok.safe_database_url


def test_log_redaction():
    text = "api_key=abc123 password: hunter2 AKIAABCDEFGHIJKLMNOP postgresql+psycopg://u:pw@host/db"
    out = redact(text)
    for secret in ("abc123", "hunter2", "AKIAABCDEFGHIJKLMNOP", ":pw@"):
        assert secret not in out
    stream = io.StringIO()
    logger = logging.getLogger("redact-test")
    h = logging.StreamHandler(stream)
    h.addFilter(RedactingFilter())
    logger.addHandler(h)
    logger.warning("token=%s", "supersecreto")
    assert "supersecreto" not in stream.getvalue()


# ------------------------------------------------------------------ contexto de mercado
def test_period_normalization():
    assert normalize_period("2021 Q3") == "2021-Q3"
    assert normalize_period("Q4'22") == "2022-Q4"
    assert normalize_period("Q1 2019") == "2019-Q1"
    with pytest.raises(MarketContextError):
        normalize_period("2021-13")


def test_market_context_long_and_wide(tmp_path):
    assert load_market_context(tmp_path).empty
    pd.DataFrame({"Quarter": ["Q1 2020", "Q2 2020"], "Samsung": [10.0, 8.0], "Others": [30.0, 32.0]}).to_csv(
        tmp_path / "wide.csv", index=False)
    with pytest.raises(MarketContextError, match="source"):
        load_market_context(tmp_path)
    (tmp_path / "market_context_sources.json").write_text(
        '{"wide.csv": {"source": "Prueba", "source_url": "https://example.org", "region": "Global"}}', encoding="utf-8")
    df = load_market_context(tmp_path)
    assert set(df["period"]) == {"2020-Q1", "2020-Q2"} and (df["data_type"] == "MARKET_SHIPMENTS").all()
    assert df.loc[(df["brand"] == "Samsung") & (df["period"] == "2020-Q1"), "share_pct"].iat[0] == 25.0


# ------------------------------------------------------------------ monitoreo
def test_psi_behaviour():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, 2000)
    assert psi(a, rng.normal(0, 1, 2000)) < 0.1
    assert psi(a, rng.normal(2, 1, 2000)) > 0.25
    assert psi([0, 0, 1, 0] * 50, [0, 1, 0, 0] * 50) < 0.01  # variable discreta: sin infinitos


def test_drift_report(monthly):
    rep = drift_report(monthly, reference_end="2024-12-01")
    assert rep["overall"] in {"estable", "moderada", "significativa"}
    assert set(rep["features"]) >= {"lag_0", "avg_price_lag_0"}


# ------------------------------------------------------------------ S3 (sin red: Stubber)
def test_s3_plan_and_pos_protection(tmp_path):
    (tmp_path / "data" / "sample_synthetic").mkdir(parents=True)
    (tmp_path / "data" / "sample_synthetic" / "x.csv").write_text("a")
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "r.md").write_text("b")
    keys = {i.key for i in plan_uploads(tmp_path, "demo")}
    assert keys == {"raw/demo/x.csv", "reports/r.md"}
    with pytest.raises(PermissionError):
        plan_uploads(tmp_path, "pos")


def test_s3_security_check_with_stub():
    # Credenciales ficticias: Stubber intercepta las llamadas, no hay red ni cuenta real.
    client = boto3.client("s3", region_name="us-east-1", aws_access_key_id="testing",
                          aws_secret_access_key="testing")
    with Stubber(client) as stub:
        stub.add_response("get_public_access_block", {"PublicAccessBlockConfiguration": {
            "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True}}, {"Bucket": "b"})
        stub.add_client_error("get_bucket_encryption", "ServerSideEncryptionConfigurationNotFoundError")
        st = bucket_security_status(client, "b")
    assert st["public_access_blocked"] is True and st["encryption"] is None
