"""Genera el dataset SINTÉTICO de demostración en data/sample_synthetic/.

Uso: python scripts/generate_synthetic_data.py [--start 2021-01] [--end 2026-11] [--seed 42]
"""

import argparse

import _bootstrap  # noqa: F401

from ml.config import SOURCES
from ml.etl.synthetic import write_synthetic_dataset

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--start", default="2021-01")
    ap.add_argument("--end", default="2026-11")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    path = write_synthetic_dataset(SOURCES["demo"].raw_dir, a.start, a.end, a.seed)
    print(f"Dataset SINTÉTICO escrito en {path} (no son ventas reales)")
