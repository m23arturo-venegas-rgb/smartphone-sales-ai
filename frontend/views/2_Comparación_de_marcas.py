import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import fetch_sales  # noqa: E402
from frontend.components.ui import brand_color, hbar, line_by_brand, setup_page, table_view  # noqa: E402

setup_page("Comparación de marcas")

df = pd.DataFrame(fetch_sales()["items"])
df["period"] = pd.to_datetime(df["period"])
years = sorted(df["period"].dt.year.unique())
sel_years = st.multiselect("Años", years, default=years[-2:])
d = df[df["period"].dt.year.isin(sel_years)]
if d.empty:
    st.info("Selecciona al menos un año.")
    st.stop()

summary = d.groupby("brand").agg(units=("units", "sum"), revenue=("revenue", "sum"),
                                  n_models=("model", "nunique")).reset_index()
summary["share_pct"] = (100 * summary["units"] / summary["units"].sum()).round(1)
summary["avg_ticket"] = (summary["revenue"] / summary["units"]).round(0)
summary = summary.sort_values("units", ascending=False)

c1, c2 = st.columns(2)
with c1:
    st.subheader("Participación en unidades (%)")
    s = summary.sort_values("share_pct")
    fig = hbar(s["brand"], s["share_pct"], [brand_color(b) for b in s["brand"]],
               s["share_pct"].map("{:.1f} %".format), "% de unidades", hover="%{y}: %{x:.1f} %")
    st.plotly_chart(fig, width="stretch")
with c2:
    st.subheader("Precio promedio por unidad (MXN)")
    s = summary.sort_values("avg_ticket")
    fig = hbar(s["brand"], s["avg_ticket"], [brand_color(b) for b in s["brand"]],
               s["avg_ticket"].map("${:,.0f}".format), "MXN por unidad", hover="%{y}: $%{x:,.0f}")
    st.plotly_chart(fig, width="stretch")

st.subheader("Participación mensual por marca (%)")
monthly = d.groupby(["period", "brand"], as_index=False)["units"].sum()
monthly["share"] = 100 * monthly["units"] / monthly.groupby("period")["units"].transform("sum")
st.plotly_chart(line_by_brand(monthly, "period", "share", y_title="% de unidades del mes"), width="stretch")
table_view(summary.rename(columns={"units": "unidades", "revenue": "ingresos_mxn", "n_models": "modelos",
                                   "share_pct": "participacion_%", "avg_ticket": "precio_promedio"}))
