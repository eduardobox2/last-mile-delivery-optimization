import streamlit as st
from streamlit_folium import st_folium

import common as C
from src.optimization import vrp
from src.visualization import maps, plots as P

CITIES = {
    "sao paulo": "São Paulo",
    "rio de janeiro": "Río de Janeiro",
    "belo horizonte": "Belo Horizonte",
    "brasilia": "Brasilia",
    "curitiba": "Curitiba",
    "porto alegre": "Porto Alegre",
    "salvador": "Salvador",
}

C.setup("Optimización de rutas", "Reparto urbano con OR-Tools comparado con un reparto manual por zonas alrededor del depósito.")


@st.cache_data(show_spinner="Optimizando rutas con OR-Tools...")
def compute_plan(city, n_stops, n_vehicles):
    if (city, n_stops, n_vehicles) == ("sao paulo", 80, 6):
        return C.route_plan(), C.route_summary()
    return vrp.plan(C.deliveries(), city=city, n_stops=n_stops, n_vehicles=n_vehicles, time_limit=2)


c1, c2, c3 = st.columns(3)
city = c1.selectbox("Ciudad", list(CITIES), format_func=lambda k: CITIES[k])
n_stops = c2.slider("Paradas del día", 30, 100, 80, 10)
n_vehicles = c3.slider("Vehículos", 3, 8, 6, 1)

plan, rs = compute_plan(city, n_stops, n_vehicles)

C.metrics(
    [
        ("Paradas", f"{rs['n_stops']}", CITIES[city], False),
        ("Por zonas", f"{rs['baseline_km']:.0f} km", f"{rs['n_vehicles_baseline']} vehículos", False),
        ("Optimizado", f"{rs['optimized_km']:.0f} km", f"{rs['n_vehicles_optimized']} vehículos", False),
        ("Distancia evitada", f"{rs['savings_pct']:.0f}%", "frente al reparto por zonas", True),
    ]
)

r1, r2 = st.columns([2, 1])
scenario = r1.radio(
    "Escenario",
    ["optimizado", "baseline"],
    horizontal=True,
    format_func=lambda s: "Optimizado" if s == "optimizado" else "Por zonas",
)
vehicles = sorted(int(v) for v in plan.loc[plan["scenario"] == scenario, "vehicle"].unique())
vehicle_opt = r2.selectbox("Inspeccionar vehículo", ["Todos"] + [f"Vehículo {v}" for v in vehicles])
selected_v = None if vehicle_opt == "Todos" else int(vehicle_opt.split()[-1])

left, right = st.columns([2, 1])
with left:
    st_folium(maps.routes_map(plan, scenario, vehicle=selected_v), height=520, use_container_width=True, returned_objects=[])
with right:
    C.chart(P.route_comparison(rs))

st.subheader("Detalle de paradas")
stops = plan[(plan["scenario"] == scenario) & (plan["order_id"] != "depot")].copy()
if selected_v is not None:
    stops = stops[stops["vehicle"] == selected_v]
stops = stops.sort_values(["vehicle", "seq"])

view = stops[["vehicle", "seq", "product_category", "weight_kg", "price", "leg_km"]].rename(
    columns={
        "vehicle": "Vehículo",
        "seq": "Parada",
        "product_category": "Categoría de producto",
        "weight_kg": "Peso (kg)",
        "price": "Valor (R$)",
        "leg_km": "Tramo (km)",
    }
)
st.dataframe(
    view.style.format({"Peso (kg)": "{:.1f}", "Valor (R$)": "{:,.0f}", "Tramo (km)": "{:.1f}"}),
    use_container_width=True,
    hide_index=True,
)
st.caption(
    "Las paradas usan la coordenada del código postal con una pequeña dispersión, porque el dataset no incluye direcciones exactas. "
    "Las distancias aéreas se multiplican por 1.3 para aproximar el trazado de calles."
)
C.source_note()
