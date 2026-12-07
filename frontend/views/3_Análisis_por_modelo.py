import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import fetch_sales, get  # noqa: E402
from frontend.components.ui import brand_color, setup_page, style, table_view  # noqa: E402

setup_page("Análisis por modelo")

brands = [b["name"] for b in get("/brands")]
c1, c2 = st.columns(2)
brand = c1.selectbox("Marca", brands)
models = get("/models", (("brand", brand),))
model = c2.selectbox("Modelo", [m["name"] for m in models])
meta = next(m for m in models if m["name"] == model)

df = pd.DataFrame(fetch_sales(brand=brand, model=model)["items"])
df["period"] = pd.to_datetime(df["period"])
color = brand_color(brand)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Gama", meta["segment"] or "—")
k2.metric("Meses con historial", len(df))
k3.metric("Unidades totales", f"{df['units'].sum():,}")
k4.metric("Promedio mensual", f"{df['units'].mean():.1f}")

st.subheader(f"Unidades mensuales — {brand} {model}")
fig = go.Figure(go.Scatter(x=df["period"], y=df["units"], mode="lines+markers", name=model,
                           line=dict(width=2, color=color), marker=dict(size=8, color=color,
                                                                        line=dict(width=2, color="white")),
                           hovertemplate="%{x|%Y-%m}: %{y:,} unidades<extra></extra>"))
fig.add_trace(go.Scatter(x=df["period"], y=df["units"].rolling(3, min_periods=1).mean(), mode="lines",
                         name="Media móvil 3 meses", line=dict(width=2, color="#666666", dash="dot"),
                         hovertemplate="Media móvil: %{y:.1f}<extra></extra>"))
st.plotly_chart(style(fig), width="stretch")

c1, c2 = st.columns(2)
with c1:
    st.subheader("Patrón por mes del año")
    season = df.assign(mes=df["period"].dt.month).groupby("mes", as_index=False)["units"].mean()
    names = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    fig = go.Figure(go.Bar(x=[names[m - 1] for m in season["mes"]], y=season["units"],
                           marker=dict(color=color, cornerradius=4),
                           hovertemplate="%{x}: %{y:.1f} unidades promedio<extra></extra>"))
    fig = style(fig, height=340, y_title="Unidades promedio")
    fig.update_layout(hovermode="closest")
    st.plotly_chart(fig, width="stretch")
with c2:
    st.subheader("Precio promedio (MXN)")
    p = df.dropna(subset=["avg_price"])
    fig = go.Figure(go.Scatter(x=p["period"], y=p["avg_price"], mode="lines", line=dict(width=2, color=color),
                               hovertemplate="%{x|%Y-%m}: $%{y:,.0f}<extra></extra>"))
    fig = style(fig, height=340, y_title="MXN")
    fig.update_yaxes(rangemode="normal")
    st.plotly_chart(fig, width="stretch")
table_view(df)
