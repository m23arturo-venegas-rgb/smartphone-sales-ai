"""Configuración central del pipeline de ML: rutas y orígenes de datos.

Cada origen de datos se mantiene SEPARADO (carpetas, artefactos y registros en BD):

* ``demo``  -> SYNTHETIC_DEMO: datos ficticios generados para probar el software.
* ``pos``   -> POS_REAL: ventas reales (sell-through) de un comercio que autorizó su uso.
* ``mx``    -> MX_NATIONAL_TRADE: serie nacional REAL de México, importaciones netas mensuales de teléfonos
  móviles (UN Comtrade, fracciones 8517.12 / 8517.13 / 8517.14). Indicador de oferta (sell-in), no venta
  al consumidor; sin desglose por marca.

El contexto de mercado (envíos de fabricantes) vive aparte en ``data/market_context`` y
nunca se mezcla con las series transaccionales.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
MARKET_CONTEXT_DIR = DATA_DIR / "market_context"


@dataclass(frozen=True)
class DataSource:
    key: str
    data_origin: str
    is_real_data: bool
    raw_dir: Path
    description: str
    data_root: Path = DATA_DIR  # configurable (p. ej. directorios temporales en pruebas)
    models_root: Path = MODELS_DIR

    @property
    def processed_dir(self) -> Path:
        return self.data_root / "processed" / self.key

    @property
    def curated_dir(self) -> Path:
        return self.data_root / "curated" / self.key

    @property
    def models_dir(self) -> Path:
        return self.models_root / self.key


SOURCES: dict[str, DataSource] = {
    "demo": DataSource(
        key="demo",
        data_origin="SYNTHETIC_DEMO",
        is_real_data=False,
        raw_dir=DATA_DIR / "sample_synthetic",
        description=(
            "Datos SINTÉTICOS de demostración (comercio ficticio). No representan ventas reales; "
            "sus métricas solo prueban que el software funciona."
        ),
    ),
    "pos": DataSource(
        key="pos",
        data_origin="POS_REAL",
        is_real_data=True,
        raw_dir=DATA_DIR / "raw" / "pos",
        description=(
            "Ventas reales al consumidor (sell-through) exportadas del punto de venta de un comercio "
            "que autorizó su uso. Cobertura limitada a ese comercio."
        ),
    ),
    "mx": DataSource(
        key="mx",
        data_origin="MX_NATIONAL_TRADE",
        is_real_data=True,
        raw_dir=DATA_DIR / "raw" / "mx_national",
        description=(
            "Serie nacional REAL de México: importaciones netas mensuales de teléfonos móviles "
            "(importaciones − exportaciones, unidades; UN Comtrade, reportante México). Es un indicador de "
            "oferta (sell-in) que aproxima el mercado nacional; no es venta al consumidor ni se desglosa por marca."
        ),
    ),
}

NATIONAL_BRAND = "México"
NATIONAL_MODEL = "Teléfonos móviles (importación neta)"


def get_source(key: str) -> DataSource:
    try:
        return SOURCES[key]
    except KeyError as exc:  # pragma: no cover - mensaje claro
        raise ValueError(f"Origen de datos desconocido: {key!r}. Opciones: {sorted(SOURCES)}") from exc


DISCLAIMER_SYNTHETIC = (
    "ATENCIÓN: resultados calculados con DATOS SINTÉTICOS de demostración. "
    "No son ventas reales ni deben usarse para decisiones comerciales."
)
