"""Resumen del mercado nacional de teléfonos móviles en México (datos reales, UN Comtrade)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import fetch_sales, get  # noqa: E402
from frontend.components.ui import FORECAST_COLOR, HISTORY_COLOR, setup_page, style, table_view  # noqa: E402

health = setup_page(
    "Mercado nacional de teléfonos móviles",
    subtitle="Pronóstico del mercado mexicano con datos oficiales de comercio exterior: la oferta que entra al "
             "país cada mes (importaciones − exportaciones), indicador adelantado de las ventas nacionales.")

sales = pd.DataFrame(fetch_sales()["items"])
if sales.empty:
    st.info("No hay datos cargados. Ejecuta `python scripts/load_database.py --source mx`.")
    st.stop()
sales["period"] = pd.to_datetime(sales["period"])
sales = sales.sort_values("period")
last = sales["period"].max()
last12 = sales[sales["period"] > last - pd.DateOffset(months=12)]
cut12, cut24 = last - pd.DateOffset(months=12), last - pd.DateOffset(months=24)
prev12 = sales[(sales["period"] <= cut12) & (sales["period"] > cut24)]

c1, c2, c3, c4 = st.columns(4)
u12, p12 = last12["units"].sum(), prev12["units"].sum()
c1.metric("Unidades últimos 12 meses", f"{u12 / 1e6:,.1f} M",
          f"{(u12 / p12 - 1) * 100:+.1f} % vs. 12 meses previos" if p12 else None)
c2.metric("Promedio mensual (12 meses)", f"{u12 / len(last12) / 1e6:,.2f} M")
c3.metric("Valor unitario de importación", f"US$ {last12['avg_price'].mean():,.0f}",
          help="Valor en aduana por teléfono importado, promedio de los últimos 12 meses.")
c4.metric("Último mes con datos", last.strftime("%Y-%m"))

roll = sales.set_index("period")["units"].rolling(12, min_periods=12).mean()
fig = go.Figure()
fig.add_trace(go.Scatter(x=sales["period"], y=sales["units"], mode="lines", name="Mensual",
                         line=dict(width=2, color=HISTORY_COLOR), fill="tozeroy",
                         fillcolor="rgba(37,125,224,0.08)",
                         hovertemplate="%{x|%Y-%m}: %{y:,.0f}<extra></extra>"))
fig.add_trace(go.Scatter(x=roll.index, y=roll.values, mode="lines", name="Promedio móvil 12 meses",
                         line=dict(width=2, color=FORECAST_COLOR),
                         hovertemplate="Promedio 12 m: %{y:,.0f}<extra></extra>"))
st.plotly_chart(style(fig, y_title="Teléfonos (unidades)", title="Unidades netas por mes"), width="stretch")

annual = (sales.assign(año=sales["period"].dt.year).groupby("año")
          .agg(meses=("units", "size"), unidades=("units", "sum"), valor_neto_usd=("revenue", "sum")).reset_index())
left, right = st.columns([3, 2])
with left:
    partial = annual["meses"] < 12
    fig = go.Figure(go.Bar(
        x=annual["año"].astype(str), y=annual["unidades"] / 1e6,
        marker=dict(color=["rgba(37,125,224,0.40)" if p else HISTORY_COLOR for p in partial], cornerradius=4),
        text=[f"{m} meses" if p else "" for m, p in zip(annual["meses"], partial, strict=True)],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{x}: %{y:,.2f} M<extra></extra>"))
    fig = style(fig, height=340, y_title="Millones de unidades", title="Total por año")
    fig.update_layout(hovermode="closest", showlegend=False, margin=dict(l=10, r=40, t=64, b=10))
    st.plotly_chart(fig, width="stretch")
with right:
    with st.container(border=True):
        st.markdown("**Estado del sistema**")
        st.markdown(f":material/api: **API:** {health['status']} · entorno `{health['app_env']}`  \n"
                    f":material/database: **Base de datos:** {health['database']}  \n"
                    f":material/model_training: **Modelo:** `{health['model_version'] or 'no entrenado'}`")
        if health["model_loaded"]:
            info = get("/model-info")
            st.caption(f"Algoritmo `{info['algorithm']}` · histórico {info['history']['start']} a "
                       f"{info['history']['end']} · horizonte máximo {info['max_horizon']} meses. "
                       "Fuente: UN Comtrade, reportante México.")
    st.caption("Si el último año está incompleto (barra más clara), compáralo por promedio mensual, no por total.")
table_view(annual, "Ver totales por año")
