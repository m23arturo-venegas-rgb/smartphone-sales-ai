"""SmartphoneSales AI — punto de entrada del dashboard (navegación).

Ejecutar: streamlit run frontend/streamlit_app.py
"""

from pathlib import Path

import streamlit as st

# Las páginas viven en views/ (equivale a pages/ del documento maestro): si la carpeta se llamara pages/,
# Streamlit mostraría su menú automático al abrir una página por URL directa, en lugar de este.
PAGES = Path(__file__).resolve().parent / "views"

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
nav.run()
