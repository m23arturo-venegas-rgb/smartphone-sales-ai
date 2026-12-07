"""Ejecuta el ETL para un origen de datos.

Uso: python scripts/run_etl.py --source demo|pos
"""

import argparse
import json

import _bootstrap  # noqa: F401

from ml.config import get_source
from ml.etl.pipeline import run_etl

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", default="demo", choices=["demo", "pos"])
    a = ap.parse_args()
    src = get_source(a.source)
    res = run_etl(src)
    q = res.quality
    summary = {k: q[k] for k in ("data_origin", "is_real_data", "data_version", "rows_raw", "rows_clean",
                                 "duplicates_removed", "rejected_missing_required", "returns_excluded",
                                 "outliers_excluded", "unit_price_missing_after_clean", "n_brands",
                                 "n_models", "n_months", "period", "zero_months_share")}
    summary["monthly_outliers_flagged"] = len(q["monthly_outliers_flagged"])
    print(json.dumps(summary, ensure_ascii=False, indent=2))
