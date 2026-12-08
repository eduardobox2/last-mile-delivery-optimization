import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import MODELS_DIR, PROCESSED_DIR
from src.features.build_features import STATE_NAMES

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"], .stMarkdown, .stSelectbox, .stSlider { font-family: 'Inter', 'Segoe UI', sans-serif; }
h1, h2, h3 { font-family: 'Fraunces', Georgia, serif !important; font-weight: 600; letter-spacing: -0.01em; color: #1F2A30; }
h1 { font-size: 2.5rem !important; padding-bottom: 0.2rem; }
h2 { font-size: 1.5rem !important; margin-top: 2rem; }

.block-container { padding-top: 2.8rem; max-width: 1180px; }
#MainMenu, footer, [data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], [data-testid="stDecoration"] { display: none; }
header[data-testid="stHeader"] { background: transparent; }

[data-testid="stSidebar"] { border-right: 1px solid #DDD5C6; }
[data-testid="stSidebarNav"] a { border-radius: 4px; }

.brand { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.1em; color: #6F7F85; padding: 0 0 0.8rem 0; border-bottom: 1px solid #DDD5C6; margin-bottom: 0.8rem; }
.lede { color: #5B6B71; font-size: 1.08rem; max-width: 720px; line-height: 1.55; margin-bottom: 1.6rem; }

.metrics { display: flex; border-top: 1px solid #1F2A30; border-bottom: 1px solid #DDD5C6; margin: 1.2rem 0 2rem 0; }
.metric { flex: 1; padding: 1.1rem 1.4rem 1.2rem 0; }
.metric + .metric { padding-left: 1.4rem; border-left: 1px solid #DDD5C6; }
.metric .label { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.09em; color: #6F7F85; font-weight: 500; }
.metric .value { font-family: 'Fraunces', Georgia, serif; font-size: 2.4rem; line-height: 1.1; color: #14505C; margin-top: 0.3rem; }
.metric .note { font-size: 0.82rem; color: #6F7F85; margin-top: 0.25rem; }
.metric.accent .value { color: #C4622D; }

.callout { border-left: 3px solid #C4622D; padding: 0.3rem 0 0.3rem 1rem; color: #1F2A30; margin: 1rem 0 1.5rem 0; max-width: 760px; }
.source { font-size: 0.8rem; color: #6F7F85; margin-top: 2.5rem; border-top: 1px solid #DDD5C6; padding-top: 0.8rem; }
</style>
"""


def setup(title, lede):
    st.set_page_config(page_title=f"{title} · Entregas", layout="wide", initial_sidebar_state="expanded")
    st.markdown(CSS, unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="lede">{lede}</p>', unsafe_allow_html=True)


def chart(fig):
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def metrics(items):
    """Renderiza una banda editorial de indicadores: (etiqueta, valor, nota, acento)."""
    html = "".join(
        f'<div class="metric{" accent" if accent else ""}"><div class="label">{label}</div>'
        f'<div class="value">{value}</div><div class="note">{note}</div></div>'
        for label, value, note, accent in items
    )
    st.markdown(f'<div class="metrics">{html}</div>', unsafe_allow_html=True)


def callout(text):
    st.markdown(f'<div class="callout">{text}</div>', unsafe_allow_html=True)


def source_note():
    st.markdown(
        '<div class="source">Datos: Olist Brazilian E-Commerce Public Dataset (2016-2018), pedidos entregados.</div>',
        unsafe_allow_html=True,
    )


def state_label(uf):
    return f"{uf} · {STATE_NAMES.get(uf, uf)}"


def sidebar_filters(df):
    st.sidebar.markdown(
        '<div style="font-size:0.72rem;text-transform:uppercase;letter-spacing:0.09em;color:#6F7F85;margin:0.8rem 0 0.4rem 0;font-weight:500;">Filtros globales</div>',
        unsafe_allow_html=True,
    )
    min_d = df["order_purchase_timestamp"].dt.date.min()
    max_d = df["order_purchase_timestamp"].dt.date.max()
    dates = st.sidebar.date_input("Periodo de compra", value=(min_d, max_d), min_value=min_d, max_value=max_d, key="flt_dates")
    if isinstance(dates, tuple) and len(dates) == 2:
        start_d, end_d = dates
    elif isinstance(dates, tuple) and len(dates) == 1:
        start_d = end_d = dates[0]
    else:
        start_d = end_d = dates

    regions = st.sidebar.multiselect("Región de destino", sorted(df["customer_region"].unique()), placeholder="Todas", key="flt_regions")
    cats = st.sidebar.multiselect("Categoría de producto", sorted(df["product_category"].unique()), placeholder="Todas", key="flt_cats")
    scope = st.sidebar.radio("Alcance del envío", ["Todos", "Otro estado", "Mismo estado"], key="flt_scope")

    mask = (df["order_purchase_timestamp"].dt.date >= start_d) & (df["order_purchase_timestamp"].dt.date <= end_d)
    if regions:
        mask &= df["customer_region"].isin(regions)
    if cats:
        mask &= df["product_category"].isin(cats)
    if scope == "Otro estado":
        mask &= df["same_state"] == 0
    elif scope == "Mismo estado":
        mask &= df["same_state"] == 1

    sub = df[mask]
    st.sidebar.caption(f"Mostrando {len(sub):,} de {len(df):,} pedidos")
    if sub.empty:
        st.warning("No hay pedidos con esa combinación de filtros.")
        st.stop()
    return sub


@st.cache_data
def deliveries():
    return pd.read_parquet(PROCESSED_DIR / "deliveries.parquet")


@st.cache_resource
def model():
    from src.features.build_features import FEATURES

    path = MODELS_DIR / "late_delivery_model.joblib"
    if path.exists():
        try:
            pipe = joblib.load(path)
            pipe.predict_proba(deliveries().head(1)[FEATURES])
            return pipe
        except Exception:
            pass
    from src.models import train as T

    df = deliveries()
    return T.train(df[~df["is_test"]])


@st.cache_data
def json_file(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@st.cache_data
def csv_file(path):
    return pd.read_csv(path)


def metrics_json():
    return json_file(MODELS_DIR / "metrics.json")


def route_summary():
    return json_file(PROCESSED_DIR / "route_summary.json")


def route_plan():
    return pd.read_parquet(PROCESSED_DIR / "route_plan.parquet")
