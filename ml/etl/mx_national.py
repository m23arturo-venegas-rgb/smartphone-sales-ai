"""ETL de la serie nacional REAL de México (origen ``mx`` / MX_NATIONAL_TRADE).

Entrada: ``data/raw/mx_national/comtrade_mx_mobile_phones_monthly.csv`` (descargado con
``scripts/download_mx_trade.py``): comercio exterior mensual de México con el mundo, fracciones
8517.12 (HS 2007-2017, teléfonos celulares, incluye smartphones), 8517.13 (smartphones, HS 2022) y
8517.14 (otros celulares, HS 2022), flujos M (importación) y X (exportación), valor en USD y unidades.

Variable objetivo: **importaciones netas en unidades** = importaciones − exportaciones de teléfonos
móviles en el mes. Es un indicador de OFERTA (sell-in) del mercado nacional: lo que entra al país para
venderse. No es venta al consumidor y no tiene desglose por marca; así se documenta en todas las salidas.

No se inventan datos: un mes sin registro se informa como faltante y el ETL se detiene si hay huecos
dentro de la serie (el modelo necesita meses consecutivos).
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from ml.config import NATIONAL_BRAND, NATIONAL_MODEL, DataSource
from ml.etl.pipeline import ETLResult, Lineage, monthly_outlier_report, save

RAW_FILE = "comtrade_mx_mobile_phones_monthly.csv"
MOBILE_CODES = {851712, 851713, 851714}
UNIT_CODE_ITEMS = 5  # Comtrade qtyUnitCode 5 = número de artículos (unidades)
SEGMENT = "nacional"


class NationalDataError(ValueError):
    """La serie nacional no cumple los requisitos (huecos, unidades distintas, flujos faltantes)."""


def read_raw(raw_dir: Path) -> tuple[pd.DataFrame, Path]:
    path = raw_dir / RAW_FILE
    if not path.exists():
        raise FileNotFoundError(f"No existe {path}. Ejecuta primero: python scripts/download_mx_trade.py")
    return pd.read_csv(path, dtype={"period": str, "flowCode": str}), path


def build_national(raw: pd.DataFrame, lineage: Lineage) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Devuelve (detalle mensual por flujo, serie mensual en el esquema curated, reporte de calidad)."""
    df = raw.copy()
    n0 = len(df)
    df = df[df["cmdCode"].astype(int).isin(MOBILE_CODES) & df["flowCode"].isin(["M", "X"])]
    lineage.add("filter_codes_flows", n0, len(df), "fracciones 8517.12/13/14; flujos M y X")

    # Algunos registros traen la cantidad solo en el campo alterno (altQty) con la misma unidad: se usa y se informa.
    qty_unit = df["qtyUnitCode"].fillna(-1).astype(int)
    qty_from_alt: list[str] = []
    if {"altQty", "altQtyUnitCode"} <= set(df.columns):
        use_alt = (qty_unit != UNIT_CODE_ITEMS) & (df["altQtyUnitCode"].fillna(-1).astype(int) == UNIT_CODE_ITEMS)
        qty_from_alt = [f"{p} {f} {c}: {q:,.0f}" for p, f, c, q in
                        df.loc[use_alt, ["period", "flowCode", "cmdCode", "altQty"]].itertuples(index=False)]
        df.loc[use_alt, "qty"] = df.loc[use_alt, "altQty"]
        df.loc[use_alt, "qtyUnitCode"] = UNIT_CODE_ITEMS
    bad_units = df[df["qtyUnitCode"].fillna(-1).astype(int) != UNIT_CODE_ITEMS]
    if not bad_units.empty:
        raise NationalDataError(f"Registros con unidad distinta a 'artículos': {bad_units['period'].tolist()[:10]}")

    df["period"] = pd.to_datetime(df["period"], format="%Y%m")
    wide = df.pivot_table(index="period", columns="flowCode", values=["qty", "primaryValue"], aggfunc="sum")
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    for col in ("qty_M", "qty_X", "primaryValue_M", "primaryValue_X"):
        if col not in wide:
            wide[col] = np.nan
    if wide["qty_M"].isna().any():
        missing = wide.index[wide["qty_M"].isna()].strftime("%Y-%m").tolist()
        raise NationalDataError(f"Meses sin importaciones: {missing}")
    exports_missing = wide.index[wide["qty_X"].isna()].strftime("%Y-%m").tolist()
    wide[["qty_X", "primaryValue_X"]] = wide[["qty_X", "primaryValue_X"]].fillna(0.0)

    full = pd.date_range(wide.index.min(), wide.index.max(), freq="MS")
    gaps = full.difference(wide.index).strftime("%Y-%m").tolist()
    if gaps:
        raise NationalDataError(f"Huecos en la serie mensual (no se inventan valores): {gaps}")

    detail = pd.DataFrame({
        "period": wide.index,
        "imports_units": wide["qty_M"].to_numpy(), "exports_units": wide["qty_X"].to_numpy(),
        "imports_value_usd": wide["primaryValue_M"].to_numpy(), "exports_value_usd": wide["primaryValue_X"].to_numpy(),
    })
    detail["net_units"] = detail["imports_units"] - detail["exports_units"]
    detail["net_value_usd"] = detail["imports_value_usd"] - detail["exports_value_usd"]
    detail["import_unit_value_usd"] = detail["imports_value_usd"] / detail["imports_units"]
    negative = detail.loc[detail["net_units"] < 0, "period"].dt.strftime("%Y-%m").tolist()
    if negative:
        raise NationalDataError(f"Meses con exportaciones mayores que importaciones: {negative}")

    monthly = pd.DataFrame({
        "period": detail["period"], "brand": NATIONAL_BRAND, "model": NATIONAL_MODEL,
        "units": detail["net_units"].round().astype(np.int64),
        "n_transactions": 0,
        "revenue": detail["net_value_usd"].round(2),
        "avg_price": detail["import_unit_value_usd"].round(2),
        "promo_share": 0.0, "segment": SEGMENT,
    })
    lineage.add("net_monthly_series", len(df), len(monthly), "unidades = importaciones − exportaciones por mes")
    quality = {
        "rows_raw": n0, "rows_clean": len(df), "months_missing": gaps, "qty_from_alt_field": qty_from_alt,
        "months_without_export_record": exports_missing,
        "net_units_negative_months": negative,
        "period": {"start": detail["period"].min().strftime("%Y-%m"), "end": detail["period"].max().strftime("%Y-%m")},
        "codes_by_period": {
            str(c): {"desde": g["period"].min().strftime("%Y-%m"), "hasta": g["period"].max().strftime("%Y-%m")}
            for c, g in df.groupby(df["cmdCode"].astype(int))
        },
        "units_definition": "importaciones − exportaciones de teléfonos móviles (unidades)",
        "value_currency": "USD",
    }
    return detail, monthly, quality


def run_national_etl(source: DataSource, raw_dir: Path | None = None, write: bool = True) -> ETLResult:
    raw_dir = raw_dir or source.raw_dir
    lineage = Lineage(source=source.key, data_origin=source.data_origin)
    raw, path = read_raw(raw_dir)
    data_version = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    lineage.add("extract", 0, len(raw), f"1 archivo: {path.name}")
    detail, monthly, quality = build_national(raw, lineage)
    quality.update({
        "data_origin": source.data_origin, "is_real_data": source.is_real_data, "data_version": data_version,
        "n_brands": 1, "n_models": 1, "n_months": int(monthly["period"].nunique()),
        "zero_months_share": round(float((monthly["units"] == 0).mean()), 4),
        "monthly_outliers_flagged": monthly_outlier_report(monthly),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    result = ETLResult(detail, monthly, pd.DataFrame(), quality, lineage, data_version)
    if write:
        save(result, source)
        detail.to_csv(source.processed_dir / "national_monthly_detail.csv", index=False)
    return result
