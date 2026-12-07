import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from frontend.components.api_client import get  # noqa: E402
from frontend.components.ui import HISTORY_COLOR, OTHER_COLOR, api_call, hbar, setup_page, style, table_view  # noqa: E402

setup_page("Evaluación del modelo")
m = api_call(get, "/metrics")
info = api_call(get, "/model-info")
if not m or not info:
    st.stop()

t, b = m["test"], m["test_best_baseline"]
st.markdown(f"Modelo `{info['algorithm']}` · versión `{m['model_version']}` · criterio de selección: "
            f"**{m['selection_metric']}** · prueba desde **{info['split']['test_start']}** "
            "(6 meses, usada una sola vez).")

k = st.columns(5)
k[0].metric("MAE (unidades)", f"{t['mae']:,.2f}", f"{t['mae'] - b['mae']:+,.2f} vs baseline", delta_color="inverse")
k[1].metric("RMSE", f"{t['rmse']:,.2f}", f"{t['rmse'] - b['rmse']:+,.2f} vs baseline", delta_color="inverse")
k[2].metric("WAPE", f"{t['wape']:.1%}", f"{(t['wape'] - b['wape']) * 100:+.1f} pp vs baseline", delta_color="inverse")
k[3].metric("sMAPE", f"{t['smape']:.1%}")
k[4].metric("Cobertura intervalo 80 %", f"{t['interval_coverage_80']:.0%}")
st.caption(f"Baseline de referencia: `{b['algorithm']}`. MAPE calculado solo con meses de venta ≠ 0 "
           f"({int(t['mape_zeros_excluded'])} observaciones con 0 excluidas): {t['mape_nonzero']:.1%}.")

st.subheader("Comparación de candidatos (backtest de origen rodante, WAPE — menor es mejor)")
comp = pd.DataFrame(m["backtest_comparison"]).sort_values("wape", ascending=False)
colors = [HISTORY_COLOR if a == info["algorithm"] else OTHER_COLOR for a in comp["algorithm"]]
labels = [f"{a}{' (baseline)' if bl else ''} · {w:.3f}"
          for a, bl, w in zip(comp["algorithm"], comp["is_baseline"], comp["wape"], strict=True)]
fig = hbar(labels, comp["wape"], colors, None, "WAPE (barras de error: desviación entre pliegues)", 320,
           "%{y}", error=comp["wape_fold_std"])
st.plotly_chart(fig, width="stretch")
st.caption("En azul, el algoritmo seleccionado; en gris, el resto.")
table_view(comp)

c1, c2 = st.columns(2)
with c1:
    st.subheader("Error por horizonte")
    h = pd.DataFrame(m["test_by_horizon"])
    fig = go.Figure(go.Bar(x=h["horizon"].astype(int).map(lambda v: f"{v} mes(es)"), y=h["mae"],
                           marker=dict(color=HISTORY_COLOR, cornerradius=4), text=h["mae"].map("{:,.2f}".format),
                           textposition="outside", hovertemplate="%{x}: MAE %{y:,.2f}<extra></extra>"))
    fig = style(fig, height=320, y_title="MAE (unidades)")
    fig.update_layout(hovermode="closest")
    st.plotly_chart(fig, width="stretch")
with c2:
    st.subheader("Importancia de variables (permutación)")
    imp = pd.Series(m["permutation_importance_test_mae"]).head(10).sort_values()
    if imp.empty:
        st.caption("El modelo seleccionado es un baseline: no aplica.")
    else:
        fig = go.Figure(go.Bar(x=imp.values, y=imp.index, orientation="h",
                               marker=dict(color=HISTORY_COLOR, cornerradius=4),
                               hovertemplate="%{y}: +%{x:.3f} MAE<extra></extra>"))
        fig = style(fig, height=320, y_title="")
        fig.update_layout(hovermode="closest")
        fig.update_xaxes(title="Aumento del MAE al permutar")
        st.plotly_chart(fig, width="stretch")

by_brand = pd.DataFrame(m["test_by_brand"])
if len(by_brand) > 1:
    st.subheader("Error por marca (prueba)")
    st.dataframe(by_brand[["brand", "mae", "rmse", "wape", "n"]].round(3), width="stretch", hide_index=True)

st.subheader("Análisis de residuos (real − pronóstico)")
r = m["residuals_test"]
rc = st.columns(4)
rc[0].metric("Sesgo medio", f"{r['mean_error_bias']:+,.2f} u.")
rc[1].metric("Desv. estándar", f"{r['std_error']:,.2f}")
rc[2].metric("% sobrepronóstico", f"{r['share_overforecast']:.0%}")
rc[3].metric("Autocorrelación lag-1", f"{r['lag1_autocorr_by_series_mean']:.2f}")

with st.expander("Ficha técnica del modelo"):
    st.json({k: info[k] for k in ("version", "algorithm", "params", "trained_at", "data_version", "strategy",
                                  "history", "split", "interval", "features")})
