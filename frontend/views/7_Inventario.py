import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import get, post  # noqa: E402
from frontend.components.ui import api_call, setup_page  # noqa: E402

health = setup_page("Apoyo a inventario")
st.markdown("""
El sistema **no tiene registros de inventario** del comercio. Esta herramienta solo funciona con las existencias y
el plazo de reabastecimiento que tú capturas, y combina esos datos con el pronóstico del modelo.
Es una regla simple y transparente: *compra sugerida = demanda en el plazo (límite superior del intervalo del 80 %)
− existencias*.
""")
if not health["model_loaded"]:
    st.error("No hay modelo entrenado.")
    st.stop()

brands = [b["name"] for b in get("/brands")]
with st.form("inv"):
    c1, c2 = st.columns(2)
    brand = c1.selectbox("Marca", brands)
    model = c2.selectbox("Modelo", [m["name"] for m in get("/models", (("brand", brand),)) if m["is_active"]])
    c3, c4 = st.columns(2)
    stock = c3.number_input("Existencias actuales (unidades)", min_value=0, max_value=100000, value=10)
    lead = c4.number_input("Plazo de reabastecimiento (meses)", min_value=1, max_value=3, value=1)
    ok = st.form_submit_button("Calcular", type="primary")

if ok:
    r = api_call(post, "/inventory/plan", {"brand": brand, "model": model, "horizon": 3,
                                           "stock_on_hand": int(stock), "lead_time_months": int(lead)})
    if r:
        k = st.columns(4)
        k[0].metric("Demanda esperada en el plazo", f"{r['expected_demand_lead_time']:.0f} u.")
        k[1].metric("Demanda con colchón (80 %)", f"{r['protective_demand_lead_time']:.0f} u.")
        k[2].metric("Compra sugerida", f"{r['suggested_order_units']} u.")
        k[3].metric("Meses de cobertura actuales",
                    "—" if r["months_of_coverage"] is None else f"{r['months_of_coverage']:.1f}")
        st.dataframe(pd.DataFrame(r["forecast"]), width="stretch", hide_index=True)
        st.warning(r["caveat"])
