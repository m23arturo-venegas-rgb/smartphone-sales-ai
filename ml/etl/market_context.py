"""Contexto de mercado: envíos de fabricantes (shipments) por marca y trimestre.

Estos datos NO son ventas al consumidor y NUNCA se mezclan con las series transaccionales
(demo o POS). Se usan solo como contexto (participación de marcas). El usuario coloca el archivo
manualmente en ``data/market_context/`` (ver README de esa carpeta); este módulo no descarga
nada ni inventa cifras.

Formato largo esperado (CSV):
    source, source_url, region, period, brand, shipments_millions
    period en formato ``YYYY-Qn`` (p. ej. 2021-Q4).

También se acepta el formato ancho de Kaggle (una columna de periodo y una columna por marca);
en ese caso ``source``/``source_url``/``region`` se toman de ``market_context_sources.json``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

DATA_TYPE = "MARKET_SHIPMENTS"
LONG_COLUMNS = ["source", "source_url", "region", "period", "brand", "shipments_millions"]
PERIOD_RE = re.compile(r"^(\d{4})\s*-?\s*Q([1-4])$|^Q([1-4])\s*[-' ]?\s*(\d{2,4})$", re.IGNORECASE)


class MarketContextError(ValueError):
    pass


def normalize_period(value: str) -> str:
    text = str(value).strip().replace("’", "'")
    m = PERIOD_RE.match(text)
    if not m:
        raise MarketContextError(f"Periodo trimestral no reconocido: {value!r} (usa YYYY-Qn)")
    if m.group(1):
        year, q = int(m.group(1)), int(m.group(2))
    else:
        q, year = int(m.group(3)), int(m.group(4))
        year = year + 2000 if year < 100 else year
    return f"{year}-Q{q}"


def wide_to_long(df: pd.DataFrame, period_col: str, meta: dict) -> pd.DataFrame:
    long = df.melt(id_vars=[period_col], var_name="brand", value_name="shipments_millions")
    long = long.rename(columns={period_col: "period"})
    for key in ("source", "source_url", "region"):
        if not meta.get(key):
            raise MarketContextError(f"Falta '{key}' en market_context_sources.json para el formato ancho")
        long[key] = meta[key]
    return long


def load_market_file(path: Path, meta: dict | None = None) -> pd.DataFrame:
    df = pd.read_csv(path) if path.suffix.lower() == ".csv" else pd.read_excel(path)
    df.columns = [str(c).strip() for c in df.columns]
    if not set(LONG_COLUMNS).issubset(df.columns):
        period_col = next((c for c in df.columns if c.lower() in {"quarter", "period", "trimestre", "periodo"}),
                          None)
        if period_col is None:
            raise MarketContextError(f"{path.name}: no tiene formato largo {LONG_COLUMNS} ni columna de periodo")
        df = wide_to_long(df, period_col, meta or {})
    df = df[LONG_COLUMNS].copy()
    df["period"] = df["period"].map(normalize_period)
    df["shipments_millions"] = pd.to_numeric(df["shipments_millions"], errors="coerce")
    df = df.dropna(subset=["shipments_millions"])
    if (df["shipments_millions"] < 0).any():
        raise MarketContextError("Hay envíos negativos")
    df["brand"] = df["brand"].astype(str).str.strip()
    df["year"] = df["period"].str[:4].astype(int)
    df["quarter"] = df["period"].str[-1].astype(int)
    df["data_type"] = DATA_TYPE
    df["source_file"] = path.name
    return df


def load_market_context(directory: Path) -> pd.DataFrame:
    """Carga todos los CSV/XLSX de la carpeta. Devuelve un DataFrame vacío si no hay archivos."""
    meta_path = directory / "market_context_sources.json"
    meta_all = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    files = sorted(p for p in directory.glob("*") if p.suffix.lower() in {".csv", ".xlsx"})
    if not files:
        return pd.DataFrame(columns=[*LONG_COLUMNS, "year", "quarter", "data_type", "source_file"])
    frames = [load_market_file(p, meta_all.get(p.name)) for p in files]
    out = pd.concat(frames, ignore_index=True)
    total = out.groupby(["source", "region", "period"])["shipments_millions"].transform("sum")
    out["share_pct"] = (100 * out["shipments_millions"] / total).round(2)
    return out.sort_values(["source", "period", "brand"]).reset_index(drop=True)
