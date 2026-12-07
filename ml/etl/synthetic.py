"""Generador de datos SINTÉTICOS de demostración.

Los datos simulan la exportación del punto de venta (POS) de un comercio FICTICIO con tres
sucursales ficticias en Puebla. Se usan únicamente para probar el software; NO son ventas
reales. Cada fila lleva ``Origen_Dato = SYNTHETIC_DEMO`` y el archivo se acompaña de un JSON de
metadatos.

Supuestos de simulación (todos inventados y documentados aquí):
* ciclo de vida: rampa de 3 meses tras el lanzamiento, decaimiento exponencial y retiro a los 36 meses;
* estacionalidad mensual con picos en mayo (Día de las Madres), noviembre (Buen Fin) y diciembre;
* promociones aleatorias (15 % de los meses por modelo) con 10 % de descuento y +30 % de demanda;
* ruido Poisson en las unidades.

Para probar el ETL se inyectan problemas de calidad controlados: duplicados exactos, precios
faltantes, marcas con mayúsculas/espacios inconsistentes, filas sin modelo, devoluciones
(unidades negativas) y algunos valores atípicos.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

SYNTHETIC_ORIGIN = "SYNTHETIC_DEMO"


@dataclass(frozen=True)
class CatalogItem:
    brand: str
    model: str
    segment: str  # gama: baja | media | alta
    launch: str  # YYYY-MM
    base_units: float  # demanda mensual base (todas las sucursales)
    price_mxn: float


# Catálogo ilustrativo: nombres de modelos comerciales existentes, pero fechas, precios y
# demanda son SUPUESTOS para la simulación.
CATALOG: list[CatalogItem] = [
    CatalogItem("Apple", "iPhone 13", "alta", "2021-10", 38, 17999),
    CatalogItem("Apple", "iPhone 14", "alta", "2022-10", 40, 19999),
    CatalogItem("Apple", "iPhone 15", "alta", "2023-10", 42, 21999),
    CatalogItem("Apple", "iPhone 16", "alta", "2024-10", 44, 22999),
    CatalogItem("Samsung", "Galaxy A32", "media", "2021-03", 55, 5499),
    CatalogItem("Samsung", "Galaxy S23", "alta", "2023-03", 18, 18999),
    CatalogItem("Samsung", "Galaxy A54", "media", "2023-04", 60, 7999),
    CatalogItem("Samsung", "Galaxy A15", "baja", "2024-01", 70, 3999),
    CatalogItem("Xiaomi", "Redmi Note 10", "media", "2021-04", 50, 4499),
    CatalogItem("Xiaomi", "Redmi Note 12", "media", "2023-03", 58, 4999),
    CatalogItem("Xiaomi", "Xiaomi 13T", "alta", "2023-10", 15, 11999),
    CatalogItem("Xiaomi", "Redmi 13C", "baja", "2023-12", 65, 2999),
    CatalogItem("Motorola", "Moto G31", "media", "2022-01", 45, 3999),
    CatalogItem("Motorola", "Moto E13", "baja", "2023-03", 55, 2299),
    CatalogItem("Motorola", "Moto G54", "media", "2023-10", 48, 4999),
    CatalogItem("Motorola", "Moto G84", "media", "2023-11", 30, 6499),
    CatalogItem("OPPO", "OPPO A57", "baja", "2022-07", 30, 3999),
    CatalogItem("OPPO", "OPPO Reno 10", "alta", "2023-08", 14, 10999),
    CatalogItem("OPPO", "OPPO A79", "media", "2024-01", 28, 5499),
    CatalogItem("vivo", "vivo Y21", "baja", "2021-09", 22, 3499),
    CatalogItem("vivo", "vivo Y36", "media", "2023-08", 24, 4999),
    CatalogItem("Huawei", "Huawei nova 9", "media", "2022-01", 16, 8999),
    CatalogItem("Huawei", "Huawei nova Y70", "baja", "2022-09", 20, 3999),
    CatalogItem("Google", "Pixel 7a", "alta", "2023-07", 8, 9999),
    CatalogItem("Google", "Pixel 8", "alta", "2023-11", 9, 13999),
]

SEASONALITY = {1: 0.85, 2: 0.80, 3: 0.90, 4: 0.95, 5: 1.15, 6: 0.95,
               7: 1.00, 8: 1.05, 9: 0.95, 10: 1.00, 11: 1.25, 12: 1.45}
BRANCHES = {
    "Sucursal Centro (ficticia)": 0.45,
    "Sucursal Angelópolis (ficticia)": 0.35,
    "Sucursal Cholula (ficticia)": 0.20,
}
LIFETIME_MONTHS = 36


def _lifecycle(age: int) -> float:
    if age < 0 or age >= LIFETIME_MONTHS:
        return 0.0
    ramp = min(1.0, (age + 1) / 3)
    return ramp * float(np.exp(-age / 30))


def generate_transactions(start: str = "2021-01", end: str = "2026-11", seed: int = 42) -> pd.DataFrame:
    """Genera transacciones sintéticas con encabezados tipo POS en español."""
    rng = np.random.default_rng(seed)
    months = pd.period_range(start, end, freq="M")
    rows: list[dict] = []
    folio = 100000
    for item in CATALOG:
        launch = pd.Period(item.launch, freq="M")
        for month in months:
            age = (month - launch).n
            life = _lifecycle(age)
            if life == 0.0:
                continue
            promo = rng.random() < 0.15
            trend = 1.0 + 0.01 * (month.year - 2021)
            lam_total = item.base_units * life * SEASONALITY[month.month] * trend * (1.3 if promo else 1.0)
            for branch, weight in BRANCHES.items():
                units_total = int(rng.poisson(lam_total * weight))
                days_in_month = month.days_in_month
                while units_total > 0:
                    qty = 2 if (units_total >= 2 and rng.random() < 0.15) else 1
                    units_total -= qty
                    day = int(rng.integers(1, days_in_month + 1))
                    discount = 10.0 if promo else 0.0
                    price = round(item.price_mxn * (1 - discount / 100), 2)
                    folio += 1
                    rows.append({
                        "Fecha": f"{month.year:04d}-{month.month:02d}-{day:02d}",
                        "Folio": f"DEMO-{folio}",
                        "Sucursal": branch,
                        "Canal": "en_linea" if rng.random() < 0.2 else "tienda",
                        "Marca": item.brand,
                        "Modelo": item.model,
                        "Gama": item.segment,
                        "Cantidad": qty,
                        "Precio_Unitario": price,
                        "Descuento_Pct": discount,
                        "Importe": round(price * qty, 2),
                        "Promocion": "SI" if promo else "NO",
                    })
    df = pd.DataFrame(rows).sort_values(["Fecha", "Folio"]).reset_index(drop=True)
    df = _inject_quality_issues(df, rng)
    df["Origen_Dato"] = SYNTHETIC_ORIGIN
    return df


def _inject_quality_issues(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    n = len(df)
    df = df.copy()
    # Precios faltantes (1 %)
    idx = rng.choice(n, size=int(n * 0.01), replace=False)
    df.loc[idx, ["Precio_Unitario", "Importe"]] = np.nan
    # Marcas con formato inconsistente (0.3 %)
    idx = rng.choice(n, size=int(n * 0.003), replace=False)
    df.loc[idx, "Marca"] = df.loc[idx, "Marca"].str.upper() + "  "
    # Filas sin modelo (0.2 %) -> deben rechazarse
    idx = rng.choice(n, size=int(n * 0.002), replace=False)
    df.loc[idx, "Modelo"] = np.nan
    # Devoluciones (0.3 %) -> unidades negativas
    idx = rng.choice(n, size=int(n * 0.003), replace=False)
    df.loc[idx, "Cantidad"] = -1
    # Atípicos de captura (3 filas): cantidades absurdas
    idx = rng.choice(n, size=3, replace=False)
    df.loc[idx, "Cantidad"] = 250
    # Duplicados exactos (0.5 %)
    dup = df.sample(frac=0.005, random_state=int(rng.integers(0, 1_000_000)))
    df = pd.concat([df, dup], ignore_index=True)
    return df.sort_values(["Fecha", "Folio"]).reset_index(drop=True)


def write_synthetic_dataset(out_dir: Path, start: str = "2021-01", end: str = "2026-11",
                            seed: int = 42) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    df = generate_transactions(start, end, seed)
    csv_path = out_dir / "SYNTHETIC_demo_pos_transactions.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    meta = {
        "data_origin": SYNTHETIC_ORIGIN,
        "is_real_data": False,
        "warning": "DATOS FICTICIOS generados por ml/etl/synthetic.py. No son ventas reales.",
        "generator": "ml/etl/synthetic.py",
        "seed": seed,
        "period": {"start": start, "end": end},
        "rows": int(len(df)),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "store": "Comercio ficticio con 3 sucursales ficticias en Puebla",
        "brands": sorted({c.brand for c in CATALOG}),
        "models": len(CATALOG),
        "injected_quality_issues": [
            "1% precios faltantes", "0.3% marcas con formato inconsistente", "0.2% filas sin modelo",
            "0.3% devoluciones (unidades negativas)", "3 filas con cantidad atípica (250)",
            "0.5% duplicados exactos",
        ],
    }
    (out_dir / "SYNTHETIC_demo_pos_transactions.metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return csv_path
