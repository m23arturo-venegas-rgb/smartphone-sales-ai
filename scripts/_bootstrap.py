"""Hace importable el proyecto al ejecutar scripts directamente y configura logging sin secretos."""

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for stream in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
for noisy in ("botocore", "urllib3", "mlflow", "alembic"):
    logging.getLogger(noisy).setLevel(logging.WARNING)
