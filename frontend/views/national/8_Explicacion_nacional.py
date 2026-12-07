"""Cómo funciona el pronóstico nacional y qué limitaciones tiene."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import get  # noqa: E402
from frontend.components.ui import api_call, setup_page  # noqa: E402

setup_page("Explicación y limitaciones",
           subtitle="De dónde salen los datos, cómo se genera el pronóstico y qué no puede decir.")
info = api_call(get, "/model-info")

left, right = st.columns(2)
with left, st.container(border=True, height="stretch"):
    st.subheader(":material/public: ¿De dónde salen los datos?")
    st.markdown("""
- **Fuente:** UN Comtrade, base oficial de comercio exterior de Naciones Unidas, con los datos aduanales que
  **México** reporta mes a mes.
- **Productos:** teléfonos para redes celulares (fracción 8517.12 hasta 2022; desde 2023 se separa en
  8517.13 *smartphones* y 8517.14 *otros celulares*). Se suman para tener una serie continua.
- **Variable pronosticada:** **unidades netas = importaciones − exportaciones** de cada mes: los teléfonos que
  entran al mercado mexicano.
- **Por qué es un buen indicador:** casi todos los teléfonos que se venden en México son importados, así que esta
  serie sigue al mercado nacional. Como referencia, IDC reportó 7 millones de envíos a México en el primer
  trimestre de 2025, del mismo orden que esta serie.
""")
with right, st.container(border=True, height="stretch"):
    st.subheader(":material/model_training: ¿Cómo funciona el pronóstico?")
    st.markdown("""
1. **ETL:** se descarga la serie mensual, se validan unidades y flujos, y se calcula el neto. Si falta un mes,
   el proceso se detiene: no se inventan valores.
2. **Variables:** valores de los meses previos, medias móviles, mismo mes del año anterior, valor unitario de
   importación y calendario, **solo con información disponible a la fecha del pronóstico**.
3. **Modelos:** se comparan baselines (último valor, estacional, media de 3 meses) con Random Forest,
   HistGradientBoosting y XGBoost mediante **validación temporal de origen rodante**; gana el de menor WAPE.
4. **Prueba:** el modelo elegido se evalúa una sola vez en los últimos 6 meses.
5. **Incertidumbre:** cada pronóstico trae un **intervalo del 80 %**.
""")

with st.container(border=True):
    st.subheader(":material/dataset: Tipos de datos — no se mezclan")
    st.dataframe(pd.DataFrame({
        "Tipo": ["Mercado nacional de México", "Envíos mundiales por marca (IDC)"],
        "Origen (data_origin)": ["MX_NATIONAL_TRADE", "MARKET_SHIPMENTS"],
        "¿Real?": ["Sí: datos aduanales oficiales", "Sí: comunicados de IDC"],
        "Uso": ["Entrenar, evaluar y pronosticar", "Contexto de mercado (no entrena)"],
    }), width="stretch", hide_index=True)

limitations = (info or {}).get("limitations", [])
if limitations:
    st.warning("**Limitaciones**\n\n" + "\n".join(f"- {lim}" for lim in limitations), icon=":material/info:")
