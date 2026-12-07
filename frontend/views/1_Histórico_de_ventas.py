import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import fetch_sales, get  # noqa: E402
from frontend.components.ui import line_by_brand, setup_page, table_view  # noqa: E402

setup_page("Histórico de ventas")

all_sales = pd.DataFrame(fetch_sales()["items"])
all_sales["period"] = pd.to_datetime(all_sales["period"])
pmin, pmax = all_sales["period"].min().date(), all_sales["period"].max().date()

f1, f2, f3 = st.columns([2, 2, 3])
start, end = f1.slider("Periodo", min_value=pmin, max_value=pmax, value=(pmin, pmax), format="YYYY-MM")
brands = [b["name"] for b in get("/brands")]
sel_brands = f2.multiselect("Marcas", brands, default=brands)
models_all = get("/models")
model_opts = [f"{m['brand']} · {m['name']}" for m in models_all if m["brand"] in sel_brands]
sel_models = f3.multiselect("Modelos (opcional: vacío = todos)", model_opts)

df = all_sales[(all_sales["period"].dt.date >= start) & (all_sales["period"].dt.date <= end)
               & all_sales["brand"].isin(sel_brands)]
if sel_models:
    df = df[(df["brand"] + " · " + df["model"]).isin(sel_models)]
if df.empty:
    st.info("No hay datos para los filtros seleccionados.")
    st.stop()

level = st.radio("Agrupar por", ["Marca", "Modelo"], horizontal=True)
if level == "Marca":
    agg = df.groupby(["period", "brand"], as_index=False)["units"].sum()
    st.plotly_chart(line_by_brand(agg, "period", "units"), width="stretch")
else:
    agg = df.assign(serie=df["brand"] + " · " + df["model"]).groupby(["period", "serie", "brand"],
                                                                      as_index=False)["units"].sum()
    if agg["serie"].nunique() > 8:
        st.caption("Más de 8 modelos: el color identifica la marca; pasa el cursor para ver el modelo.")
    import plotly.graph_objects as go

    from frontend.components.ui import brand_color, style
    fig = go.Figure()
    for serie, d in agg.groupby("serie"):
        fig.add_trace(go.Scatter(x=d["period"], y=d["units"], name=serie, mode="lines",
                                 line=dict(width=2, color=brand_color(d["brand"].iat[0])),
                                 hovertemplate=f"{serie}: %{{y:,.0f}}<extra></extra>"))
    st.plotly_chart(style(fig), width="stretch")

c1, c2, c3 = st.columns(3)
c1.metric("Unidades en el periodo", f"{df['units'].sum():,}")
c2.metric("Ingresos estimados (MXN)", f"${df['revenue'].sum():,.0f}")
c3.metric("Transacciones", f"{df['n_transactions'].sum():,}")
table_view(df.sort_values(["period", "brand", "model"]), "Ver detalle mensual en tabla")
st.download_button("Descargar CSV", df.to_csv(index=False).encode("utf-8"), "historico_filtrado.csv", "text/csv")
