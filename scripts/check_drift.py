"""Informe de deriva de datos (PSI) entre el periodo de entrenamiento del modelo activo y meses recientes.

Uso: python scripts/check_drift.py --source demo [--reference-end 2026-05-01]
Sin --reference-end usa el inicio del conjunto de prueba del modelo activo como corte.
"""

import argparse
import json

import _bootstrap  # noqa: F401
import pandas as pd

from ml.config import SOURCES, get_source
from ml.etl.pipeline import load_curated
from ml.monitoring.drift import drift_report

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", default="demo", choices=sorted(SOURCES))
    ap.add_argument("--reference-end")
    a = ap.parse_args()
    src = get_source(a.source)
    ref_end = a.reference_end
    if not ref_end:
        latest = json.loads((src.models_dir / "latest.json").read_text(encoding="utf-8"))
        meta = json.loads((src.models_dir / latest["version"] / "metadata.json").read_text(encoding="utf-8"))
        ref_end = str((pd.Timestamp(meta["split"]["test_start"]) - pd.DateOffset(months=1)).date())
    report = drift_report(load_curated(src), ref_end)
    report["data_origin"] = src.data_origin
    out = src.processed_dir / "drift_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Guardado en {out}")
