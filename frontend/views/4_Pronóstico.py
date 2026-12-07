import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import fetch_sales, get, post  # noqa: E402
from frontend.components.ui import (  # noqa: E402
    FORECAST_COLOR,
    HISTORY_COLOR,
    api_call,
    is_national,
    setup_page,
    style,
    table_view,
)

health = setup_page("Pronóstico", subtitle="Unidades esperadas para los próximos 1 a 3 meses, con intervalo del 80 %.")
if not health["model_loaded"]:
    st.error("No hay modelo entrenado. Ejecuta `python scripts/train_model.py`.")
    st.stop()

national = is_national(health)
brands = [b["name"] for b in get("/brands")]
with st.form("forecast"):
    if national:
        st.markdown("Serie: **teléfonos móviles que entran al mercado mexicano** (importaciones netas, unidades).")
        brand = brands[0]
        model = get("/models", (("brand", brand),))[0]["name"]
        horizon = st.number_input("Meses a pronosticar", min_value=1, max_value=3, value=3)
    else:
        c1, c2, c3 = st.columns([2, 3, 1])
        brand = c1.selectbox("Marca", brands)
        models = get("/models", (("brand", brand),))
        model = c2.selectbox("Modelo", [m["name"] for m in models if m["is_active"]])
        horizon = c3.number_input("Meses", min_value=1, max_value=3, value=3)
    submitted = st.form_submit_button("Generar pronóstico", type="primary")

if submitted:
    res = api_call(post, "/predictions", {"brand": brand, "model": model, "horizon": int(horizon)})
    if res:
        st.session_state["last_forecast"] = res
        get.clear()

res = st.session_state.get("last_forecast")
if res:
    hist = pd.DataFrame(fetch_sales(brand=res["brand"], model=res["model"])["items"])
    hist["period"] = pd.to_datetime(hist["period"])
    hist = hist.tail(24)
    fc = pd.DataFrame(res["forecast"])
    fc["target_period"] = pd.to_datetime(fc["target_period"])
    anchor = hist.iloc[-1]

    title = "Mercado nacional de México" if national else f"{res['brand']} {res['model']}"
    st.subheader(f"{title} — pronóstico desde {res['origin_period'][:7]}")
    x_band = [anchor["period"], *fc["target_period"]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x_band + x_band[::-1],
                             y=[anchor["units"], *fc["upper_80"]] + [*fc["lower_80"][::-1], anchor["units"]],
                             mode="lines", fill="toself", fillcolor="rgba(244,114,48,0.18)", line=dict(width=0),
                             name="Intervalo 80 %", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=hist["period"], y=hist["units"], mode="lines", name="Histórico",
                             line=dict(width=2, color=HISTORY_COLOR),
                             hovertemplate="Histórico: %{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=x_band, y=[anchor["units"], *fc["predicted_units"]], mode="lines+markers",
                             name="Pronóstico", line=dict(width=2, color=FORECAST_COLOR, dash="dash"),
                             marker=dict(size=8, line=dict(width=2, color="white")),
                             customdata=[[None, None], *fc[["lower_80", "upper_80"]].to_numpy().tolist()],
                             hovertemplate="Pronóstico: %{y:,.0f} (80 %: %{customdata[0]:,.0f}–%{customdata[1]:,.0f})"
                                           "<extra></extra>"))
    st.plotly_chart(style(fig), width="stretch")

    cols = st.columns(len(fc))
    for col, r in zip(cols, fc.itertuples(), strict=True):
        col.metric(f"{r.target_period:%Y-%m} (h={r.horizon})", f"{r.predicted_units:,.0f} u.",
                   f"80 %: {r.lower_80:,.0f}–{r.upper_80:,.0f}", delta_color="off")
    st.caption(res["uncertainty_note"] + f" Modelo `{res['model_version']}` · solicitud `{res['request_id']}`.")
    table_view(fc.rename(columns={"target_period": "mes", "predicted_units": "pronostico", "horizon": "horizonte"}))

st.divider()
st.subheader("Historial de predicciones")
hist_pred = get("/predictions", (("limit", 300),))
if hist_pred["total"]:
    hp = pd.DataFrame(hist_pred["items"])
    st.dataframe(hp[["created_at", "brand", "model", "origin_period", "target_period", "horizon",
                     "predicted_units", "lower_80", "upper_80", "model_version"]],
                 width="stretch", hide_index=True)
else:
    st.caption("Aún no hay predicciones registradas.")
