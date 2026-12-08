import folium

from src.features.build_features import STATE_NAMES
from src.visualization.plots import CLAY, PETROL, SERIES

BASE_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
REF_TILES = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}"
ATTR = "Esri, HERE, Garmin"


def _base_map(location, zoom):
    m = folium.Map(location=location, zoom_start=zoom, tiles=BASE_TILES, attr=ATTR, control_scale=True)
    folium.TileLayer(tiles=REF_TILES, attr="Esri", overlay=True, control=False).add_to(m)
    return m


def state_map(df, min_orders=100):
    raw = (
        df.groupby("customer_state")
        .agg(orders=("is_late", "size"), late=("is_late", "mean"), lat=("customer_lat", "mean"), lng=("customer_lng", "mean"))
        .reset_index()
    )
    g = raw[raw["orders"] >= min_orders]
    if g.empty:
        g = raw
    m = _base_map([-14.5, -51], 4)
    vmax = max(g["late"].max(), 1e-6)
    for _, r in g.iterrows():
        t = r["late"] / vmax
        uf = r["customer_state"]
        folium.CircleMarker(
            [r["lat"], r["lng"]],
            radius=6 + 22 * (r["orders"] / g["orders"].max()) ** 0.5,
            color=CLAY if t > 0.5 else PETROL,
            weight=1.5,
            fill=True,
            fill_opacity=0.35 + 0.4 * t,
            tooltip=f"{STATE_NAMES.get(uf, uf)} ({uf}): {r['late']:.1%} tardíos · {int(r['orders']):,} pedidos",
        ).add_to(m)
    return m


def routes_map(route_df, scenario="optimizado", vehicle=None):
    d = route_df[route_df["scenario"] == scenario]
    depot = d.iloc[0]
    m = _base_map([depot["lat"], depot["lng"]], 11)
    shown = d if vehicle is None else d[d["vehicle"] == vehicle]
    for v, g in shown.groupby("vehicle"):
        g = g.sort_values("seq")
        color = SERIES[(int(v) - 1) % len(SERIES)]
        folium.PolyLine(
            g[["lat", "lng"]].values.tolist(),
            color=color,
            weight=3.5 if vehicle is not None else 3,
            opacity=0.88,
            tooltip=f"Vehículo {int(v)} · {len(g) - 2} paradas",
        ).add_to(m)
        for _, r in g.iloc[1:-1].iterrows():
            cat = f": {r['product_category']}" if "product_category" in r and isinstance(r["product_category"], str) else ""
            folium.CircleMarker(
                [r["lat"], r["lng"]],
                radius=4 if vehicle is not None else 3.5,
                color=color,
                fill=True,
                fill_opacity=1,
                tooltip=f"Vehículo {int(v)} · Parada {int(r['seq'])}{cat}",
            ).add_to(m)
    folium.Marker([depot["lat"], depot["lng"]], tooltip="Depósito", icon=folium.Icon(color="black", icon="home")).add_to(m)
    bounds_df = shown if not shown.empty else d
    m.fit_bounds([[bounds_df["lat"].min(), bounds_df["lng"].min()], [bounds_df["lat"].max(), bounds_df["lng"].max()]], padding=(24, 24))
    return m
