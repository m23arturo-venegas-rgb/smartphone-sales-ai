"""Pipeline ETL reproducible: extracción -> validación -> limpieza -> agregación mensual -> carga.

Cada paso registra filas de entrada/salida en un log de trazabilidad (``lineage.json``), y las
filas descartadas se guardan con su motivo (``rejected_rows.csv``). La versión de datos es el
hash SHA-256 de los archivos de origen.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from ml.config import DataSource
from ml.etl.schema import (
    SchemaError,
    load_mapping_file,
    normalize_brand,
    normalize_text,
    to_canonical,
)

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_UNITS_PER_TRANSACTION = 20  # por encima se considera error de captura (configurable)
INACTIVE_AFTER_MONTHS = 3  # sin ventas en los últimos N meses -> modelo descontinuado


@dataclass
class Lineage:
    source: str
    data_origin: str
    steps: list[dict] = field(default_factory=list)

    def add(self, step: str, rows_in: int, rows_out: int, detail: str) -> None:
        self.steps.append({"step": step, "rows_in": rows_in, "rows_out": rows_out, "detail": detail})
        logger.info("ETL %-22s %7d -> %7d  %s", step, rows_in, rows_out, detail)


@dataclass
class ETLResult:
    transactions: pd.DataFrame
    monthly: pd.DataFrame
    rejected: pd.DataFrame
    quality: dict
    lineage: Lineage
    data_version: str


# ---------------------------------------------------------------- extracción
def discover_files(raw_dir: Path) -> list[Path]:
    files = sorted(p for p in raw_dir.glob("*") if p.suffix.lower() in SUPPORTED_EXTENSIONS)
    if not files:
        raise FileNotFoundError(f"No hay archivos CSV/Excel en {raw_dir}")
    return files


def file_sha256(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def read_file(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, dtype=str, keep_default_na=True, encoding="utf-8-sig")
    return pd.read_excel(path, dtype=str)


def extract(raw_dir: Path) -> tuple[pd.DataFrame, list[Path]]:
    files = discover_files(raw_dir)
    mapping_path = raw_dir / "column_mapping.json"
    explicit = load_mapping_file(mapping_path) if mapping_path.exists() else None
    frames = []
    for path in files:
        df = to_canonical(read_file(path), explicit)
        df["source_file"] = path.name
        frames.append(df)
    return pd.concat(frames, ignore_index=True), files


# ---------------------------------------------------------------- validación y limpieza
def _reject(rejected: list[pd.DataFrame], df: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
    if mask.any():
        bad = df[mask].copy()
        bad["reject_reason"] = reason
        rejected.append(bad)
    return df[~mask]


def clean(df: pd.DataFrame, source: DataSource, lineage: Lineage,
          max_units: int = MAX_UNITS_PER_TRANSACTION) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    rejected: list[pd.DataFrame] = []
    quality: dict = {"rows_raw": int(len(df))}
    quality["missing_by_column_raw"] = {c: int(v) for c, v in df.isna().sum().items() if v}

    # Coherencia del origen declarado en el archivo (si existe la columna)
    declared = df["data_origin"].dropna().unique().tolist()
    if declared and any(d != source.data_origin for d in declared):
        raise SchemaError(
            f"El archivo declara origen {declared} pero se está cargando como {source.data_origin}. "
            "No se mezclan orígenes de datos."
        )
    df = df.assign(data_origin=source.data_origin)

    # Duplicados exactos
    n0 = len(df)
    dup_mask = df.drop(columns=["source_file"]).duplicated(keep="first")
    df = _reject(rejected, df, dup_mask, "duplicado_exacto")
    quality["duplicates_removed"] = int(dup_mask.sum())
    lineage.add("deduplicate", n0, len(df), "duplicados exactos eliminados")

    # Tipos
    n0 = len(df)
    df = df.assign(
        sale_date=pd.to_datetime(df["sale_date"], errors="coerce", dayfirst=False),
        units=pd.to_numeric(df["units"], errors="coerce"),
        unit_price=pd.to_numeric(df["unit_price"], errors="coerce"),
        discount_pct=pd.to_numeric(df["discount_pct"], errors="coerce"),
        amount=pd.to_numeric(df["amount"], errors="coerce"),
        brand=df["brand"].map(normalize_brand),
        model=df["model"].map(normalize_text),
        branch=df["branch"].map(normalize_text),
        channel=df["channel"].map(normalize_text),
        segment=df["segment"].map(normalize_text),
    )
    bad = df["sale_date"].isna() | df["brand"].isna() | df["model"].isna() | df["units"].isna()
    df = _reject(rejected, df, bad, "campo_obligatorio_faltante_o_invalido")
    quality["rejected_missing_required"] = int(bad.sum())
    lineage.add("validate_required", n0, len(df), "fecha/marca/modelo/unidades válidos")

    # Devoluciones (unidades <= 0): no son ventas
    n0 = len(df)
    ret = df["units"] <= 0
    df = _reject(rejected, df, ret, "devolucion_o_unidades_no_positivas")
    quality["returns_excluded"] = int(ret.sum())
    lineage.add("exclude_returns", n0, len(df), "unidades <= 0 excluidas")

    # Atípicos de captura por transacción
    n0 = len(df)
    out = df["units"] > max_units
    df = _reject(rejected, df, out, f"atipico_unidades_mayor_a_{max_units}")
    quality["outliers_excluded"] = int(out.sum())
    lineage.add("exclude_outliers", n0, len(df), f"unidades por transacción > {max_units}")

    # Precio faltante: se deriva del importe si es posible; si no, queda nulo (no se inventa)
    derivable = df["unit_price"].isna() & df["amount"].notna()
    df.loc[derivable, "unit_price"] = df.loc[derivable, "amount"] / df.loc[derivable, "units"]
    quality["unit_price_derived_from_amount"] = int(derivable.sum())
    quality["unit_price_missing_after_clean"] = int(df["unit_price"].isna().sum())
    lineage.add("price_completion", len(df), len(df),
                "precio unitario derivado de importe/unidades cuando existe; si no, nulo")

    df = df.assign(units=df["units"].astype(int)).sort_values("sale_date").reset_index(drop=True)
    quality["rows_clean"] = int(len(df))
    quality["period"] = {"start": str(df["sale_date"].min().date()), "end": str(df["sale_date"].max().date())}
    rej = pd.concat(rejected, ignore_index=True) if rejected else pd.DataFrame()
    return df, rej, quality


# ---------------------------------------------------------------- agregación
def aggregate_monthly(df: pd.DataFrame, inactive_after: int = INACTIVE_AFTER_MONTHS) -> pd.DataFrame:
    """Agrega por mes/marca/modelo y rellena con 0 los meses sin ventas dentro de la vida activa.

    Vida activa: desde el primer mes con ventas hasta el último; si el último mes con ventas está
    a menos de ``inactive_after`` meses del fin de los datos, se extiende hasta el fin (modelo vigente).
    Antes del lanzamiento o tras el retiro no se rellena: no hay evidencia de que estuviera en catálogo.
    """
    d = df.assign(period=df["sale_date"].dt.to_period("M"),
                  revenue=df["unit_price"] * df["units"],
                  promo_flag=df["promotion"].astype(str).str.upper().isin(["SI", "SÍ", "YES", "TRUE", "1"]))
    g = d.groupby(["period", "brand", "model"], observed=True)
    monthly = g.agg(units=("units", "sum"), n_transactions=("units", "size"),
                    revenue=("revenue", "sum"), avg_price=("unit_price", "mean"),
                    promo_share=("promo_flag", "mean")).reset_index()
    segment = d.dropna(subset=["segment"]).groupby(["brand", "model"])["segment"].agg(
        lambda s: s.mode().iat[0])
    end = monthly["period"].max()
    filled = []
    for (brand, model), s in monthly.groupby(["brand", "model"]):
        first, last = s["period"].min(), s["period"].max()
        if (end - last).n < inactive_after:
            last = end
        idx = pd.period_range(first, last, freq="M")
        s = s.set_index("period").reindex(idx)
        s.index.name = "period"
        s["brand"], s["model"] = brand, model
        s[["units", "n_transactions"]] = s[["units", "n_transactions"]].fillna(0)
        s["revenue"] = s["revenue"].fillna(0.0)
        s["promo_share"] = s["promo_share"].fillna(0.0)
        filled.append(s.reset_index())
    out = pd.concat(filled, ignore_index=True)
    out["segment"] = [segment.get((b, m), pd.NA) for b, m in zip(out["brand"], out["model"], strict=True)]
    out["units"] = out["units"].astype(int)
    out["n_transactions"] = out["n_transactions"].astype(int)
    out["period"] = out["period"].dt.to_timestamp()
    return out.sort_values(["brand", "model", "period"]).reset_index(drop=True)


def monthly_outlier_report(monthly: pd.DataFrame, k: float = 3.0) -> list[dict]:
    """Marca meses atípicos por serie (IQR robusto). Solo reporta; no modifica los datos."""
    flagged = []
    for (brand, model), s in monthly.groupby(["brand", "model"]):
        q1, q3 = np.percentile(s["units"], [25, 75])
        iqr = q3 - q1
        hi = q3 + k * iqr
        for _, r in s[s["units"] > hi].iterrows():
            flagged.append({"brand": brand, "model": model, "period": str(r["period"].date()),
                            "units": int(r["units"]), "upper_fence": float(hi)})
    return flagged


# ---------------------------------------------------------------- orquestación y carga
def run_etl(source: DataSource, raw_dir: Path | None = None, write: bool = True) -> ETLResult:
    raw_dir = raw_dir or source.raw_dir
    lineage = Lineage(source=source.key, data_origin=source.data_origin)
    raw, files = extract(raw_dir)
    data_version = file_sha256(files)
    lineage.add("extract", 0, len(raw), f"{len(files)} archivo(s): {[f.name for f in files]}")

    clean_df, rejected, quality = clean(raw, source, lineage)
    monthly = aggregate_monthly(clean_df)
    lineage.add("aggregate_monthly", len(clean_df), len(monthly),
                "suma por mes/marca/modelo; ceros dentro de la vida activa del modelo")

    quality.update({
        "data_origin": source.data_origin,
        "is_real_data": source.is_real_data,
        "data_version": data_version,
        "n_brands": int(monthly["brand"].nunique()),
        "n_models": int(monthly[["brand", "model"]].drop_duplicates().shape[0]),
        "n_months": int(monthly["period"].nunique()),
        "series_length": monthly.groupby(["brand", "model"]).size().describe().round(2).to_dict(),
        "zero_months_share": round(float((monthly["units"] == 0).mean()), 4),
        "monthly_outliers_flagged": monthly_outlier_report(monthly),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    result = ETLResult(clean_df, monthly, rejected, quality, lineage, data_version)
    if write:
        save(result, source)
    return result


def save(result: ETLResult, source: DataSource) -> None:
    source.processed_dir.mkdir(parents=True, exist_ok=True)
    source.curated_dir.mkdir(parents=True, exist_ok=True)
    result.transactions.to_parquet(source.processed_dir / "transactions_clean.parquet", index=False)
    if not result.rejected.empty:
        result.rejected.astype(str).to_csv(source.processed_dir / "rejected_rows.csv", index=False)
    result.monthly.to_parquet(source.curated_dir / "monthly_sales.parquet", index=False)
    result.monthly.to_csv(source.curated_dir / "monthly_sales.csv", index=False)
    (source.processed_dir / "quality_report.json").write_text(
        json.dumps(result.quality, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (source.processed_dir / "lineage.json").write_text(json.dumps(
        {"source": result.lineage.source, "data_origin": result.lineage.data_origin,
         "data_version": result.data_version, "steps": result.lineage.steps},
        ensure_ascii=False, indent=2), encoding="utf-8")


def load_curated(source: DataSource) -> pd.DataFrame:
    path = source.curated_dir / "monthly_sales.parquet"
    if not path.exists():
        raise FileNotFoundError(f"No existe {path}. Ejecuta primero: python scripts/run_etl.py --source {source.key}")
    return pd.read_parquet(path)
