import numpy as np
import pandas as pd
import pytest

from src.features.build_features import build_features, business_days, haversine_km
from src.optimization.vrp import baseline_routes, distance_matrix, plan, route_length, solve_vrp


def test_haversine_sao_paulo_rio():
    # Distancia aérea conocida: ~358 km
    d = haversine_km(-23.55, -46.63, -22.91, -43.17)
    assert d == pytest.approx(358, abs=5)


def test_business_days_excludes_weekends():
    start = pd.Series(pd.to_datetime(["2018-01-01"]))  # lunes
    end = pd.Series(pd.to_datetime(["2018-01-08"]))  # lunes siguiente
    assert business_days(start, end)[0] == 5


def test_late_flag_and_delay():
    df = pd.DataFrame(
        {
            "order_purchase_timestamp": pd.to_datetime(["2018-03-01 10:00", "2018-03-01 10:00"]),
            "order_delivered_customer_date": pd.to_datetime(["2018-03-12 09:00", "2018-03-08 09:00"]),
            "order_estimated_delivery_date": pd.to_datetime(["2018-03-10 23:59", "2018-03-10 23:59"]),
            "seller_lat": [-23.5] * 2, "seller_lng": [-46.6] * 2,
            "customer_lat": [-22.9] * 2, "customer_lng": [-43.2] * 2,
            "customer_state": ["RJ", "RJ"], "seller_state": ["SP", "SP"],
            "price": [100.0, 100.0], "freight_value": [20.0, 20.0],
        }
    )
    out = build_features(df)
    assert out["is_late"].tolist() == [1, 0]
    assert out["delay_days"].tolist() == [2, -2]


def test_vrp_serves_all_stops_and_beats_baseline():
    rng = np.random.default_rng(0)
    lat = np.r_[-23.55, -23.55 + rng.normal(0, 0.1, 30)]
    lng = np.r_[-46.63, -46.63 + rng.normal(0, 0.1, 30)]
    m = distance_matrix(lat, lng)
    routes = solve_vrp(m, n_vehicles=3, capacity=12, time_limit=2)
    served = sorted(n for r in routes for n in r if n != 0)
    assert served == list(range(1, 31))
    base = baseline_routes(lat, lng, 3, 12)
    assert sum(route_length(m, r) for r in routes) < sum(route_length(m, r) for r in base)


def test_category_translation_and_custom_vrp():
    rng = np.random.default_rng(1)
    n = 16
    df = pd.DataFrame(
        {
            "order_id": [f"o{i}" for i in range(n)],
            "customer_city": ["rio de janeiro"] * n,
            "customer_lat": -22.91 + rng.normal(0, 0.03, n),
            "customer_lng": -43.17 + rng.normal(0, 0.03, n),
            "seller_lat": [-23.55] * n,
            "seller_lng": [-46.63] * n,
            "customer_state": ["RJ"] * n,
            "seller_state": ["SP"] * n,
            "order_purchase_timestamp": pd.to_datetime(["2018-03-01 10:00"] * n),
            "order_delivered_customer_date": pd.to_datetime(["2018-03-10 10:00"] * n),
            "order_estimated_delivery_date": pd.to_datetime(["2018-03-12 23:59"] * n),
            "price": [120.0] * n,
            "freight_value": [25.0] * n,
            "product_category_name": ["beleza_saude"] * 8 + ["slug_desconocido"] * 8,
            "product_weight_g": [500.0] * 15 + [np.nan],
        }
    )
    feats = build_features(df)
    assert feats.loc[0, "product_category"] == "Salud y belleza"
    assert feats.loc[15, "product_category"] == "Otros productos"
    assert feats.loc[15, "weight_kg"] == pytest.approx(0.5)

    routes, summary = plan(feats, city="rio de janeiro", n_stops=12, n_vehicles=3, time_limit=1)
    assert summary["city"] == "rio de janeiro"
    assert summary["n_stops"] == 12
    assert {"product_category", "weight_kg", "leg_km"}.issubset(routes.columns)
