"""Entrena, valida temporalmente y serializa el modelo de pronóstico.

Uso: python scripts/train_model.py --source demo|pos [--no-mlflow]
"""

import argparse
import json
import os

import _bootstrap  # noqa: F401

from ml.config import SOURCES, get_source
from ml.etl.pipeline import load_curated
from ml.training.report import write_results_report
from ml.training.train import train

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", default="demo", choices=sorted(SOURCES))
    ap.add_argument("--no-mlflow", action="store_true")
    a = ap.parse_args()
    src = get_source(a.source)
    monthly = load_curated(src)
    lineage = json.loads((src.processed_dir / "lineage.json").read_text(encoding="utf-8"))
    res = train(monthly, src, lineage["data_version"], use_mlflow=not a.no_mlflow,
                tracking_uri=os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"),
                experiment=os.getenv("MLFLOW_EXPERIMENT", "smartphone-sales-forecast"))
    report = write_results_report(res, src)
    m = res["metrics"]
    print(json.dumps({"version": res["version"], "algorithm": res["metadata"]["algorithm"],
                      "test": {k: round(v, 4) for k, v in m["test"].items()},
                      "baseline_test": {k: (round(v, 4) if isinstance(v, float) else v)
                                        for k, v in m["test_best_baseline"].items()},
                      "improvement_vs_baseline_wape_pct": m["improvement_vs_baseline_wape_pct"],
                      "mlflow": res["metadata"]["mlflow"], "report": str(report)}, indent=2, ensure_ascii=False))
