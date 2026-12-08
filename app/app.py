import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import common as C
from src.features.build_features import STATE_NAMES
from src.visualization import plots as P

st.set_page_config(page_title="Entregas a tiempo · Olist", layout="wide", initial_sidebar_state="expanded")


def resumen():
    C.setup(
        "Entregas a tiempo en Brasil",
        "Análisis de 95,891 pedidos reales de e-commerce: dónde y cuándo se retrasan las entregas, "
        "qué lo explica y cómo se puede ordenar mejor el reparto.",
    )

    df = C.sidebar_filters(C.deliveries())
    m = C.metrics_json()
    rs = C.route_summary()

    C.metrics(
        [
            ("Pedidos analizados", f"{len(df):,}", "en la selección", False),
            ("Entrega mediana", f"{df['delivery_days'].median():.1f} días", f"plazo prometido: {df['promised_days'].median():.1f}", False),
            ("Entregas tardías", f"{df['is_late'].mean():.1%}", "llegaron después de la fecha prometida", True),
            ("Poder predictivo", f"{m['roc_auc']:.2f}", "AUC del modelo en datos no vistos", False),
        ]
    )

    min_callout = min(500, max(20, len(df) // 20))
    by_state = df.groupby("customer_state").agg(n=("is_late", "size"), late=("is_late", "mean"))
    worst = by_state[by_state["n"] >= min_callout].sort_values("late", ascending=False)
    if worst.empty:
        worst = by_state.sort_values("late", ascending=False)
    top = worst.index[0]
    top_name = STATE_NAMES.get(top, top)
    C.callout(
        f"<b>{top_name} ({top})</b> concentra la mayor tasa de retraso en esta selección ({worst.iloc[0]['late']:.1%}). "
        f"En una muestra de {rs['n_stops']} entregas en la ciudad de São Paulo, la optimización de rutas reduce la distancia recorrida en <b>{rs['savings_pct']:.0f}%</b> frente a un reparto por zonas."
    )

    c1, c2 = st.columns([2, 1])
    rank_by = c1.radio("Agrupar ranking por", ["Estado de destino", "Categoría de producto"], horizontal=True)
    min_orders = c2.slider("Mínimo de pedidos por grupo", 50, 1000, 300, 50)

    left, right = st.columns([3, 2] if rank_by == "Estado de destino" else [5, 4])
    with left:
        C.chart(P.monthly_trend(df))
    with right:
        if rank_by == "Estado de destino":
            C.chart(P.late_rate_by_state(df, min_orders=min_orders, title="Estados con más retrasos").update_layout(height=380))
        else:
            C.chart(P.late_rate_by_category(df, min_orders=min_orders, title="Retrasos por categoría").update_layout(height=380))

    C.chart(P.delivery_distribution(df))
    C.source_note()


st.sidebar.markdown(
    '<div class="brand">Logística de última milla<br><span style="text-transform:none;letter-spacing:0;color:#1F2A30;font-weight:500;">Olist · Brasil 2016–2018</span></div>',
    unsafe_allow_html=True,
)

pg = st.navigation(
    [
        st.Page(resumen, title="Resumen", default=True),
        st.Page("pages/1_Retrasos_por_region.py", title="Retrasos por región", url_path="Retrasos_por_region"),
        st.Page("pages/2_Modelo.py", title="Modelo de retrasos", url_path="Modelo"),
        st.Page("pages/3_Rutas.py", title="Optimización de rutas", url_path="Rutas"),
    ]
)
pg.run()
