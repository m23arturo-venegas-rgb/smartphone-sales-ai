"""Descarga la serie mensual OFICIAL de comercio exterior de teléfonos móviles de México (UN Comtrade).

Fuente: UN Comtrade, acceso público de consulta (preview, sin credenciales), reportante México (484).
Fracciones del Sistema Armonizado:
  * 851712  Teléfonos para redes celulares o inalámbricas (HS 2007-2017; incluye smartphones). Vigente hasta 2022.
  * 851713  Smartphones (HS 2022).        * 851714  Otros teléfonos para redes celulares (HS 2022).
Se guardan importaciones (M) y exportaciones (X) en valor (USD) y unidades. Es un indicador de OFERTA
(sell-in), no ventas al consumidor.

Uso:  python scripts/download_mx_trade.py --start 2015-01 --end 2026-09
El acceso público admite un periodo por consulta y limita la frecuencia: el script espera entre consultas,
reintenta ante 429 y reanuda (no vuelve a pedir meses ya descargados).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.config import DATA_DIR  # noqa: E402

URL = "https://comtradeapi.un.org/public/v1/preview/C/M/HS"
CODES = "851712,851713,851714"
OUT_DIR = DATA_DIR / "raw" / "mx_national"
RAW_JSON = OUT_DIR / "comtrade_raw"
OUT_CSV = OUT_DIR / "comtrade_mx_mobile_phones_monthly.csv"
COLS = ["period", "flowCode", "cmdCode", "primaryValue", "qty", "qtyUnitCode", "altQty", "altQtyUnitCode",
        "netWgt"]


def months(start: str, end: str) -> list[str]:
    return [p.strftime("%Y%m") for p in pd.period_range(start, end, freq="M")]


def fetch(period: str, pause: float, retries: int = 6) -> dict:
    params = {"reporterCode": 484, "cmdCode": CODES, "flowCode": "M,X", "period": period,
              "partnerCode": 0, "partner2Code": 0, "customsCode": "C00", "motCode": 0}
    for attempt in range(retries):
        r = requests.get(URL, params=params, timeout=60)
        if r.status_code == 429:
            time.sleep(pause * (attempt + 2))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"Comtrade siguió limitando las consultas para {period}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default="2015-01")
    ap.add_argument("--end", default="2026-09")
    ap.add_argument("--pause", type=float, default=6.0, help="segundos entre consultas")
    args = ap.parse_args()

    RAW_JSON.mkdir(parents=True, exist_ok=True)
    for per in months(args.start, args.end):
        path = RAW_JSON / f"{per}.json"
        if path.exists():
            continue
        data = fetch(per, args.pause)
        path.write_text(json.dumps(data), encoding="utf-8")
        print(per, "registros:", data.get("count"), flush=True)
        time.sleep(args.pause)

    rows = []
    for path in sorted(RAW_JSON.glob("*.json")):
        for rec in json.loads(path.read_text(encoding="utf-8")).get("data") or []:
            rows.append({c: rec.get(c) for c in COLS})
    df = pd.DataFrame(rows, columns=COLS).sort_values(["period", "flowCode", "cmdCode"])
    df.to_csv(OUT_CSV, index=False)
    meta = {
        "source": "UN Comtrade (https://comtradeplus.un.org), acceso público preview, reportante México (484)",
        "commodity_codes": CODES, "flows": "M (importaciones), X (exportaciones)", "partner": "Mundo",
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "months_with_data": int(df["period"].nunique()), "rows": len(df),
        "data_origin": "MX_NATIONAL_TRADE", "is_real_data": True,
        "note": "Indicador de oferta (sell-in): importaciones netas de teléfonos móviles; no es venta al consumidor.",
    }
    (OUT_DIR / "comtrade_mx_mobile_phones_monthly.metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Listo: {OUT_CSV} ({len(df)} filas, {meta['months_with_data']} meses)")


if __name__ == "__main__":
    main()
