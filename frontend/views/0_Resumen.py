"""Página de resumen del dashboard."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import fetch_sales, get  # noqa: E402
from frontend.components.ui import brand_color, hbar, setup_page, table_view  # noqa: E402

health = setup_page("Resumen")
st.caption("Sistema de análisis y pronóstico de ventas de smartphones para pequeños comercios de Puebla.")

sales = pd.DataFrame(fetch_sales()["items"])
if sales.empty:
    st.info("No hay ventas cargadas. Ejecuta `python scripts/load_database.py`.")
    st.stop()
sales["period"] = pd.to_datetime(sales["period"])
last = sales["period"].max()
last12 = sales[sales["period"] > last - pd.DateOffset(months=12)]
cut12, cut24 = last - pd.DateOffset(months=12), last - pd.DateOffset(months=24)
prev12 = sales[(sales["period"] <= cut12) & (sales["period"] > cut24)]

c1, c2, c3, c4 = st.columns(4)
delta = (last12["units"].sum() / prev12["units"].sum() - 1) * 100 if prev12["units"].sum() else None
c1.metric("Unidades (últimos 12 meses)", f"{last12['units'].sum():,}",
          f"{delta:+.1f} % vs. 12 meses previos" if delta is not None else None)
c2.metric("Marcas", sales["brand"].nunique())
c3.metric("Modelos", sales[["brand", "model"]].drop_duplicates().shape[0])
c4.metric("Último mes con datos", last.strftime("%Y-%m"))

st.subheader("Unidades por marca — últimos 12 meses")
by_brand = last12.groupby("brand", as_index=False)["units"].sum().sort_values("units")
fig = hbar(by_brand["brand"], by_brand["units"], [brand_color(b) for b in by_brand["brand"]],
           by_brand["units"].map("{:,}".format), "Unidades", 360, "%{y}: %{x:,} unidades")
st.plotly_chart(fig, width="stretch")
table_view(by_brand.sort_values("units", ascending=False))

st.subheader("Estado del sistema")
s1, s2, s3 = st.columns(3)
s1.write(f"**API:** {health['status']} · entorno `{health['app_env']}`")
s2.write(f"**Base de datos:** {health['database']}")
s3.write(f"**Modelo:** `{health['model_version'] or 'no entrenado'}`")
if health["model_loaded"]:
    info = get("/model-info")
    st.caption(f"Algoritmo `{info['algorithm']}` · histórico {info['history']['start']} a {info['history']['end']} · "
               f"horizonte máximo {info['max_horizon']} meses. Usa el menú lateral para explorar cada sección.")
