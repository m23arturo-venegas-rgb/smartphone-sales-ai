"""Esquema canónico de transacciones de venta y mapeo de columnas POS.

Cualquier exportación POS (CSV/Excel) se traduce a este esquema mediante sinónimos de
encabezados o un archivo de mapeo explícito (``column_mapping.json``). Así, incorporar datos
reales de un comercio no requiere cambiar código.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["sale_date", "brand", "model", "units"]
OPTIONAL_COLUMNS = [
    "transaction_id", "branch", "channel", "segment", "unit_price",
    "discount_pct", "amount", "promotion", "data_origin",
]
CANONICAL_COLUMNS = REQUIRED_COLUMNS + OPTIONAL_COLUMNS

# Sinónimos normalizados (minúsculas, sin acentos, separadores -> "_")
SYNONYMS: dict[str, list[str]] = {
    "sale_date": ["sale_date", "fecha", "fecha_venta", "date", "fecha_de_venta", "fecha_ticket"],
    "brand": ["brand", "marca", "fabricante", "manufacturer"],
    "model": ["model", "modelo", "mobile_model", "producto", "descripcion_modelo"],
    "units": ["units", "cantidad", "unidades", "units_sold", "qty", "quantity", "piezas"],
    "transaction_id": ["transaction_id", "folio", "ticket", "id_venta", "id_transaccion"],
    "branch": ["branch", "sucursal", "tienda", "store", "punto_de_venta"],
    "channel": ["channel", "canal", "canal_venta"],
    "segment": ["segment", "gama", "categoria", "category"],
    "unit_price": ["unit_price", "precio_unitario", "precio", "price", "price_per_unit"],
    "discount_pct": ["discount_pct", "descuento_pct", "descuento", "discount"],
    "amount": ["amount", "importe", "total", "monto", "total_price"],
    "promotion": ["promotion", "promocion", "promo"],
    "data_origin": ["data_origin", "origen_dato", "origen"],
}

KNOWN_BRANDS = {
    "apple": "Apple", "iphone": "Apple", "samsung": "Samsung", "xiaomi": "Xiaomi",
    "redmi": "Xiaomi", "motorola": "Motorola", "moto": "Motorola", "oppo": "OPPO",
    "vivo": "vivo", "huawei": "Huawei", "google": "Google", "pixel": "Google",
}


class SchemaError(ValueError):
    """El archivo no contiene las columnas mínimas o su mapeo es inválido."""


def normalize_header(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    text = re.sub(r"[^0-9a-zA-Z]+", "_", text.strip().lower())
    return text.strip("_")


def load_mapping_file(path: Path) -> dict[str, str]:
    """Lee un mapeo explícito ``{"columna_en_archivo": "columna_canonica"}``."""
    mapping = json.loads(path.read_text(encoding="utf-8"))
    invalid = {v for v in mapping.values() if v not in CANONICAL_COLUMNS}
    if invalid:
        raise SchemaError(f"Columnas canónicas inválidas en {path.name}: {sorted(invalid)}")
    return mapping


def resolve_columns(columns: list[str], explicit: dict[str, str] | None = None) -> dict[str, str]:
    """Devuelve ``{columna_original: columna_canonica}``. El mapeo explícito tiene prioridad."""
    resolved: dict[str, str] = {}
    used: set[str] = set()
    explicit = explicit or {}
    for col in columns:
        if col in explicit:
            resolved[col] = explicit[col]
            used.add(explicit[col])
    lookup = {syn: canon for canon, syns in SYNONYMS.items() for syn in syns}
    for col in columns:
        if col in resolved:
            continue
        canon = lookup.get(normalize_header(col))
        if canon and canon not in used:
            resolved[col] = canon
            used.add(canon)
    missing = [c for c in REQUIRED_COLUMNS if c not in used]
    if missing:
        raise SchemaError(
            f"Faltan columnas obligatorias {missing}. Columnas encontradas: {list(columns)}. "
            "Agrega un column_mapping.json o renombra los encabezados."
        )
    return resolved


def to_canonical(df: pd.DataFrame, explicit: dict[str, str] | None = None) -> pd.DataFrame:
    mapping = resolve_columns(list(df.columns), explicit)
    out = df[list(mapping)].rename(columns=mapping)
    for col in CANONICAL_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out[CANONICAL_COLUMNS]


def normalize_brand(value: object) -> object:
    if pd.isna(value):
        return pd.NA
    text = re.sub(r"\s+", " ", str(value)).strip()
    if not text:
        return pd.NA
    return KNOWN_BRANDS.get(text.lower(), text[:1].upper() + text[1:])


def normalize_text(value: object) -> object:
    if pd.isna(value):
        return pd.NA
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or pd.NA
