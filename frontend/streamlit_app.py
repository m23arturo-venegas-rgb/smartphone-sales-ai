"""SmartphoneSales AI — punto de entrada del dashboard (navegación).

Ejecutar: streamlit run frontend/streamlit_app.py

El menú depende del origen de datos activo en la API (DATA_SOURCE):
* ``mx`` (MX_NATIONAL_TRADE): mercado nacional de México con datos reales; sin páginas de marca, modelo ni
  inventario de tienda, porque la serie nacional no tiene ese desglose.
* ``demo`` / ``pos``: análisis de un comercio por marca y modelo.
"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from frontend.components.api_client import APIError, get  # noqa: E402
from frontend.components.ui import NATIONAL_ORIGIN  # noqa: E402

# Las páginas viven en views/ (equivale a pages/ del documento maestro): si la carpeta se llamara pages/,
# Streamlit mostraría su menú automático al abrir una página por URL directa, en lugar de este.
PAGES = Path(__file__).resolve().parent / "views"
NATIONAL = PAGES / "national"

try:
    origin = get("/health")["data"]["data_origin"]
except APIError:
    origin = None  # cada página informa que la API no está disponible

if origin == NATIONAL_ORIGIN:
    nav = st.navigation({
        "General": [st.Page(NATIONAL / "0_Resumen_nacional.py", title="Resumen", icon="🏠", default=True)],
        "Análisis": [st.Page(NATIONAL / "1_Serie_nacional.py", title="Histórico nacional", icon="📈")],
        "Pronóstico": [
            st.Page(PAGES / "4_Pronóstico.py", title="Pronóstico", icon="🔮"),
            st.Page(PAGES / "5_Evaluación_del_modelo.py", title="Evaluación del modelo", icon="🧪"),
        ],
        "Contexto": [
            st.Page(PAGES / "6_Contexto_de_mercado.py", title="Contexto de mercado", icon="🚚"),
            st.Page(NATIONAL / "8_Explicacion_nacional.py", title="Explicación y limitaciones", icon="ℹ️"),
        ],
    })
else:
    nav = st.navigation({
        "General": [st.Page(PAGES / "0_Resumen.py", title="Resumen", icon="🏠", default=True)],
        "Análisis": [
            st.Page(PAGES / "1_Histórico_de_ventas.py", title="Histórico de ventas", icon="📈"),
            st.Page(PAGES / "2_Comparación_de_marcas.py", title="Comparación de marcas", icon="📊"),
            st.Page(PAGES / "3_Análisis_por_modelo.py", title="Análisis por modelo", icon="📱"),
        ],
        "Pronóstico": [
            st.Page(PAGES / "4_Pronóstico.py", title="Pronóstico", icon="🔮"),
            st.Page(PAGES / "5_Evaluación_del_modelo.py", title="Evaluación del modelo", icon="🧪"),
            st.Page(PAGES / "7_Inventario.py", title="Apoyo a inventario", icon="📦"),
        ],
        "Contexto": [
            st.Page(PAGES / "6_Contexto_de_mercado.py", title="Contexto de mercado", icon="🚚"),
            st.Page(PAGES / "8_Explicación_y_limitaciones.py", title="Explicación y limitaciones", icon="ℹ️"),
        ],
    })
with st.sidebar:
    sub = ("Mercado nacional de México · UN Comtrade" if origin == NATIONAL_ORIGIN
           else "Análisis de ventas por marca y modelo")
    st.markdown(f'<p class="ss-sidebar-brand">📱 SmartphoneSales AI</p><p class="ss-sidebar-sub">{sub}</p>',
                unsafe_allow_html=True)
nav.run()
