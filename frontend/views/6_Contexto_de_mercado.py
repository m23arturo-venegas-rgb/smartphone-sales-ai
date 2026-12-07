import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import get  # noqa: E402
from frontend.components.ui import line_by_brand, setup_page, table_view  # noqa: E402

setup_page("Contexto de mercado", show_origin=False)  # esta página muestra datos reales de IDC
st.info("Datos **reales** publicados por IDC: **envíos de fabricantes (shipments) a nivel mundial**, no ventas "
        "al consumidor en México. Se muestran como contexto por marca y no se usan para entrenar el modelo.",
        icon="🌎")

res = get("/market-context")
if not res["available"]:
    st.info(res["note"])
    st.markdown("""
**Cómo incorporarlo (requiere tu acción):**
1. Descarga manualmente un dataset de envíos trimestrales (por ejemplo, los listados en `reports/data_sources.md`,
   sección 3.C) respetando su licencia y atribución.
2. Colócalo en `data/market_context/` y registra su fuente en `market_context_sources.json`.
3. Ejecuta `python scripts/load_database.py --source demo`.
""")
    st.stop()

df = pd.DataFrame(res["items"])
source = st.selectbox("Fuente", sorted(df["source"].unique()))
d = df[df["source"] == source]
urls = " · ".join(sorted(d["source_url"].unique()))
st.caption(f"Región: {', '.join(d['region'].unique())} · Fuentes: {urls}. \"Otros\" agrupa a todas las marcas "
           "fuera del top 5 de IDC (incluye Motorola, Huawei, Google, Transsion, etc.).")
metric = st.radio("Mostrar", ["Participación (%)", "Envíos (millones)"], horizontal=True)
col = "share_pct" if metric.startswith("Part") else "shipments_millions"
fmt = ".1f"
unit = " M" if col == "shipments_millions" else " %"
st.plotly_chart(line_by_brand(d, "period", col, y_title=metric, value_format=fmt, value_suffix=unit),
                width="stretch")
table_view(d)
