"""Componentes visuales compartidos: configuración de página, avisos de origen y estilo Plotly.

Paleta categórica validada para daltonismo (scripts/validate_palette.js del skill de visualización,
modo claro: todas las comprobaciones PASS; 4 colores con contraste < 3:1 → cada gráfica ofrece vista de
tabla). El color sigue a la MARCA (fijo), nunca a su posición en el ranking.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.components.api_client import APIError, get

BRAND_ORDER = ["Samsung", "Apple", "Xiaomi", "Motorola", "OPPO", "vivo", "Huawei", "Google"]
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BRAND_COLORS = dict(zip(BRAND_ORDER, PALETTE, strict=True))
OTHER_COLOR = "#8a8a8a"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
FORECAST_COLOR = "#f47230"
NATIONAL_ORIGIN = "MX_NATIONAL_TRADE"
HISTORY_COLOR = "#257de0"


def brand_color(brand: str) -> str:
    return BRAND_COLORS.get(brand, OTHER_COLOR)


def setup_page(title: str, icon: str = "📱", show_origin: bool = True) -> dict | None:
    st.set_page_config(page_title=f"{title} · SmartphoneSales AI", page_icon=icon, layout="wide")
    st.title(title)
    try:
        health = get("/health")
    except APIError as exc:
        st.error(f"API no disponible: {exc.detail}. Inicia el backend con "
                 "`uvicorn backend.app.main:app --port 8000`.")
        st.stop()
    if show_origin:
        data_banner(health["data"])
    return health


def data_banner(data: dict) -> None:
    """Etiqueta discreta del origen de los datos (no se presentan datos de demostración como reales)."""
    if data["data_origin"] == NATIONAL_ORIGIN:
        st.caption("Datos reales: importaciones netas de teléfonos móviles de México (UN Comtrade)")
    elif not data["is_real_data"]:
        st.caption("Datos de demostración")
    else:
        st.caption(f"Datos reales de punto de venta ({data['data_origin']})")


def is_national(health: dict) -> bool:
    return health["data"]["data_origin"] == NATIONAL_ORIGIN


def style(fig: go.Figure, height: int = 420, y_title: str = "Unidades") -> go.Figure:
    fig.update_layout(
        height=height, template="simple_white", margin=dict(l=10, r=10, t=40, b=10),
        font=dict(color=TEXT, size=13), hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_color=TEXT),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=TEXT_2))
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, linecolor=GRID, title=y_title,
                     tickfont=dict(color=TEXT_2), rangemode="tozero")
    return fig


def line_by_brand(df: pd.DataFrame, x: str, y: str, color_col: str = "brand", y_title: str = "Unidades",
                  label_last: bool = True, value_format: str = ",.0f", value_suffix: str = "") -> go.Figure:
    fig = go.Figure()
    present = [b for b in BRAND_ORDER if b in set(df[color_col])] + sorted(set(df[color_col]) - set(BRAND_ORDER))
    for b in present:
        d = df[df[color_col] == b].sort_values(x)
        mode = "lines+markers" if len(d) <= 12 else "lines"
        fig.add_trace(go.Scatter(x=d[x], y=d[y], name=b, mode=mode, line=dict(width=2, color=brand_color(b)),
                                 marker=dict(size=8),
                                 hovertemplate=f"{b}: %{{y:{value_format}}}{value_suffix}<extra></extra>"))
        if label_last and len(present) <= 4 and not d.empty:
            fig.add_annotation(x=d[x].iloc[-1], y=d[y].iloc[-1], text=b, showarrow=False, xanchor="left",
                               xshift=6, font=dict(color=TEXT, size=12))
    return style(fig, y_title=y_title)


def table_view(df: pd.DataFrame, label: str = "Ver datos en tabla") -> None:
    with st.expander(label):
        st.dataframe(df, width="stretch", hide_index=True)


def hbar(labels, values, colors, text=None, x_title: str = "", height: int = 380, hover: str = "%{y}: %{x:,}",
         error=None) -> go.Figure:
    """Barras horizontales con margen a la derecha para que las etiquetas de valor no se recorten."""
    values = [float(v) for v in values]
    errs = [float(e) for e in error] if error is not None else [0.0] * len(values)
    fig = go.Figure(go.Bar(
        x=values, y=list(labels), orientation="h", marker=dict(color=list(colors), cornerradius=4),
        text=None if text is None else list(text), textposition="outside", cliponaxis=False,
        error_x=None if error is None else dict(type="data", array=errs, color="#999999", thickness=1.5),
        hovertemplate=hover + "<extra></extra>"))
    fig = style(fig, height=height, y_title="")
    fig.update_layout(hovermode="closest", showlegend=False, margin=dict(l=10, r=40, t=20, b=10))
    top = max((v + e for v, e in zip(values, errs, strict=True)), default=1.0)
    fig.update_xaxes(title=x_title, range=[0, top * 1.18], showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    return fig


def api_call(fn, *args, **kwargs):
    """Ejecuta una llamada a la API mostrando el error al usuario en lugar de romper la página."""
    try:
        return fn(*args, **kwargs)
    except APIError as exc:
        st.error(f"Error de la API ({exc.status}): {exc.detail}")
        return None
