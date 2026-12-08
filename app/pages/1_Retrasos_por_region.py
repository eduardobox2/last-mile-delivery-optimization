import streamlit as st
from streamlit_folium import st_folium

import common as C
from src.features.build_features import STATE_NAMES
from src.visualization import maps, plots as P

C.setup("Retrasos por región", "Dónde se concentran las entregas tardías y cómo influyen la distancia y la época del año.")

df = C.sidebar_filters(C.deliveries())

col1, col2 = st.columns(2)
states = col1.multiselect(
    "Estados específicos",
    sorted(df["customer_state"].unique()),
    format_func=C.state_label,
    placeholder="Todos los estados de la selección",
)
dist_range = col2.slider("Distancia vendedor-cliente (km)", 0, 3500, (0, 3500), 50)

if states:
    df = df[df["customer_state"].isin(states)]
df = df[(df["distance_km"] >= dist_range[0]) & (df["distance_km"] <= dist_range[1])]
if df.empty:
    st.warning("No hay pedidos en ese rango de distancia y estados.")
    st.stop()

C.metrics(
    [
        ("Pedidos", f"{len(df):,}", "en la selección", False),
        ("Entrega mediana", f"{df['delivery_days'].median():.1f} días", "desde la compra", False),
        ("Tardíos", f"{df['is_late'].mean():.1%}", "sobre la fecha prometida", True),
        ("Distancia mediana", f"{df['distance_km'].median():,.0f} km", "vendedor a cliente", False),
    ]
)

min_n = max(10, min(100, len(df) // 20))
left, right = st.columns(2)
with left:
    C.chart(P.late_rate_by_state(df, min_orders=min_n))
with right:
    C.chart(P.distance_effect(df))

st.subheader("Mapa de destinos")
st_folium(maps.state_map(df, min_orders=min_n), height=460, use_container_width=True, returned_objects=[])
st.caption("El tamaño indica volumen de pedidos; el color terracota marca los estados con más retrasos.")

st.subheader("Resumen por estado")
summary = (
    df.groupby(["customer_state", "customer_region"], as_index=False)
    .agg(
        pedidos=("is_late", "size"),
        dias=("delivery_days", "median"),
        distancia=("distance_km", "median"),
        tardios=("is_late", "mean"),
    )
    .sort_values("tardios", ascending=False)
)
summary["Estado"] = summary["customer_state"].map(lambda uf: f"{STATE_NAMES.get(uf, uf)} ({uf})")
view = summary[["Estado", "customer_region", "pedidos", "dias", "distancia", "tardios"]].rename(
    columns={
        "customer_region": "Región",
        "pedidos": "Pedidos",
        "dias": "Entrega (días)",
        "distancia": "Distancia (km)",
        "tardios": "Tardíos",
    }
)
st.dataframe(
    view.style.format({"Pedidos": "{:,}", "Entrega (días)": "{:.1f}", "Distancia (km)": "{:,.0f}", "Tardíos": "{:.1%}"}),
    use_container_width=True,
    hide_index=True,
)
C.source_note()
