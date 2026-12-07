import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st  # noqa: E402

from frontend.components.api_client import get  # noqa: E402
from frontend.components.ui import api_call, setup_page  # noqa: E402

setup_page("Explicación y limitaciones")
info = api_call(get, "/model-info")

st.header("¿Cómo funciona?")
st.markdown("""
1. **ETL**: las ventas del punto de venta se validan (fechas, marca, modelo, unidades), se eliminan duplicados,
   devoluciones y errores de captura, y se agregan por **mes, marca y modelo**.
2. **Variables**: para cada mes se calculan ventas recientes (último mes, medias móviles, mismo mes del año anterior),
   antigüedad del modelo, participación en su marca, precio y promociones, **solo con información disponible a esa
   fecha** (sin fuga de información).
3. **Modelos**: se comparan baselines (ingenuo, estacional, media móvil) con Random Forest, HistGradientBoosting y
   XGBoost mediante **validación temporal de origen rodante**. Se elige el de menor WAPE.
4. **Prueba**: el modelo elegido se evalúa una sola vez en los últimos 6 meses, que no se usaron para decidir.
5. **Incertidumbre**: cada pronóstico trae un **intervalo del 80 %** basado en los errores históricos del modelo.
""")

st.header("Tipos de datos — no se mezclan")
st.table({
    "Tipo": ["Ventas POS reales", "Datos sintéticos de demostración", "Envíos de fabricantes"],
    "Origen (data_origin)": ["POS_REAL", "SYNTHETIC_DEMO", "MARKET_SHIPMENTS"],
    "¿Son ventas al consumidor?": ["Sí (de ese comercio)", "No: ficticios", "No: envíos al canal"],
    "Uso": ["Entrenar y evaluar", "Probar el software", "Contexto de mercado"],
})

st.header("Limitaciones")
for lim in (info or {}).get("limitations", []):
    st.markdown(f"- {lim}")
st.markdown("""
- Las métricas con datos sintéticos **no** indican el desempeño esperado con ventas reales.
- Un pronóstico mensual por modelo no sustituye el conocimiento del comercio (lanzamientos, promociones de proveedores).
- El horizonte se limitó a 1–3 meses porque la incertidumbre crece rápido con el plazo.
- Las ventas registradas subestiman la demanda si hubo faltantes de inventario.
""")
