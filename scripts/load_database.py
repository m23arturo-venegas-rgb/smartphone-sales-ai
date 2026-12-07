"""Aplica migraciones y carga en la BD la capa curated, el modelo activo y el contexto de mercado.

Uso: python scripts/load_database.py --source demo|pos [--skip-market]
La BD se toma de DATABASE_URL (SQLite por defecto; PostgreSQL cuando esté configurado).
"""

import argparse

import _bootstrap  # noqa: F401
from alembic import command
from alembic.config import Config

from backend.app.core.config import get_settings
from backend.app.database.session import get_sessionmaker
from backend.app.services.data_loader import load_market_context, load_monthly_sales, register_model_version
from ml.config import MARKET_CONTEXT_DIR, PROJECT_ROOT, SOURCES, get_source
from ml.etl.market_context import load_market_context as read_market
from ml.etl.pipeline import load_curated

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", default="demo", choices=sorted(SOURCES))
    ap.add_argument("--skip-market", action="store_true")
    a = ap.parse_args()
    print(f"Base de datos: {get_settings().safe_database_url}")
    command.upgrade(Config(str(PROJECT_ROOT / "alembic.ini")), "head")
    src = get_source(a.source)
    with get_sessionmaker()() as db:
        n = load_monthly_sales(db, load_curated(src), src)
        mv = register_model_version(db, src)
        print(f"Ventas mensuales cargadas ({src.data_origin}): {n}")
        print(f"Modelo activo: {mv.version if mv else 'ninguno (ejecuta scripts/train_model.py)'}")
        if not a.skip_market:
            market = read_market(MARKET_CONTEXT_DIR)
            if market.empty:
                print("Contexto de mercado: sin archivos en data/market_context/ (ver README de esa carpeta)")
            else:
                print(f"Contexto de mercado cargado: {load_market_context(db, market)} filas")
