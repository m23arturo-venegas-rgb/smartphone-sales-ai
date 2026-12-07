"""Serie histórica nacional: unidades netas y valor unitario de importación."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import fetch_sales  # noqa: E402
from frontend.components.ui import HISTORY_COLOR, setup_page, style, table_view  # noqa: E402

setup_page("Histórico nacional")

df = pd.DataFrame(fetch_sales()["items"])
if df.empty:
    st.info("No hay datos cargados.")
    st.stop()
df["period"] = pd.to_datetime(df["period"])
df = df.sort_values("period")
pmin, pmax = df["period"].min().date(), df["period"].max().date()
start, end = st.slider("Periodo", min_value=pmin, max_value=pmax, value=(pmin, pmax), format="YYYY-MM")
df = df[(df["period"].dt.date >= start) & (df["period"].dt.date <= end)]

st.subheader("Teléfonos móviles que entran al mercado mexicano (importaciones − exportaciones)")
fig = go.Figure(go.Scatter(x=df["period"], y=df["units"], mode="lines", name="Unidades netas",
                           line=dict(width=2, color=HISTORY_COLOR),
                           hovertemplate="%{x|%Y-%m}: %{y:,.0f} teléfonos<extra></extra>"))
st.plotly_chart(style(fig, y_title="Teléfonos (unidades)"), width="stretch")

st.subheader("Valor unitario de importación (US$ por teléfono)")
fig = go.Figure(go.Scatter(x=df["period"], y=df["avg_price"], mode="lines", name="US$ por teléfono",
                           line=dict(width=2, color=HISTORY_COLOR),
                           hovertemplate="%{x|%Y-%m}: US$ %{y:,.0f}<extra></extra>"))
st.plotly_chart(style(fig, y_title="US$ por teléfono"), width="stretch")
st.caption("Valor en aduana declarado por unidad; no es el precio al consumidor (no incluye impuestos ni margen).")

c1, c2, c3 = st.columns(3)
c1.metric("Unidades en el periodo", f"{df['units'].sum():,.0f}")
c2.metric("Valor neto (US$)", f"{df['revenue'].sum() / 1e9:,.2f} mil millones")
c3.metric("Meses", f"{len(df)}")
out = df[["period", "units", "revenue", "avg_price"]].rename(columns={
    "period": "mes", "units": "unidades_netas", "revenue": "valor_neto_usd", "avg_price": "valor_unitario_import_usd"})
table_view(out, "Ver detalle mensual en tabla")
st.download_button("Descargar CSV", out.to_csv(index=False).encode("utf-8"), "serie_nacional_mx.csv", "text/csv")
