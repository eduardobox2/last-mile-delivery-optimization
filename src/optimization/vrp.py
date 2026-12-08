import numpy as np
import pandas as pd
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from src.config import CFG, SEED
from src.features.build_features import haversine_km

# Las calles no son línea recta: se escala la distancia aérea
DETOUR_FACTOR = 1.3


def distance_matrix(lat, lng):
    """Matriz de distancias en metros (enteros, como exige OR-Tools)."""
    lat, lng = np.asarray(lat), np.asarray(lng)
    d = haversine_km(lat[:, None], lng[:, None], lat[None, :], lng[None, :])
    return (d * 1000 * DETOUR_FACTOR).round().astype(int)


def select_stops(deliveries, city=None, n_stops=None, seed=SEED, jitter_deg=0.004):
    """Muestra pedidos de una ciudad. El jitter reparte las paradas dentro del código postal."""
    cfg = CFG["vrp"]
    city = city or cfg["city"]
    n_stops = n_stops or cfg["n_stops"]
    rng = np.random.default_rng(seed)
    pool = deliveries[deliveries["customer_city"] == city]
    if pool.empty:
        raise ValueError(f"No hay pedidos para la ciudad: {city}")
    extra = [c for c in ("product_category", "weight_kg", "price") if c in pool.columns]
    stops = pool.sample(min(n_stops, len(pool)), random_state=seed)[
        ["order_id", "customer_lat", "customer_lng", *extra]
    ].copy()
    stops["lat"] = stops["customer_lat"] + rng.normal(0, jitter_deg, len(stops))
    stops["lng"] = stops["customer_lng"] + rng.normal(0, jitter_deg, len(stops))
    return stops[["order_id", "lat", "lng", *extra]].reset_index(drop=True)


def route_length(matrix, route):
    return int(sum(matrix[a, b] for a, b in zip(route[:-1], route[1:])))


def baseline_routes(lat, lng, n_vehicles, capacity):
    """Reparto manual típico: paradas ordenadas por ángulo alrededor del depósito (barrido)
    y cortadas en lotes según la capacidad del vehículo."""
    lat, lng = np.asarray(lat), np.asarray(lng)
    angle = np.arctan2(lat[1:] - lat[0], lng[1:] - lng[0])
    stops = [int(i) + 1 for i in np.argsort(angle)]
    routes = []
    for v in range(n_vehicles):
        chunk = stops[v * capacity : (v + 1) * capacity]
        if chunk:
            routes.append([0, *chunk, 0])
    return routes


def solve_vrp(matrix, n_vehicles, capacity, time_limit=None, demands=None):
    """VRP con capacidad: minimiza la distancia total de todas las rutas."""
    time_limit = time_limit or CFG["vrp"]["time_limit_seconds"]
    n = len(matrix)
    demands = demands if demands is not None else [0] + [1] * (n - 1)

    manager = pywrapcp.RoutingIndexManager(n, n_vehicles, 0)
    routing = pywrapcp.RoutingModel(manager)

    def dist_cb(i, j):
        return int(matrix[manager.IndexToNode(i)][manager.IndexToNode(j)])

    transit = routing.RegisterTransitCallback(dist_cb)
    routing.SetArcCostEvaluatorOfAllVehicles(transit)

    demand_cb = routing.RegisterUnaryTransitCallback(lambda i: demands[manager.IndexToNode(i)])
    routing.AddDimensionWithVehicleCapacity(demand_cb, 0, [capacity] * n_vehicles, True, "Capacity")

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.seconds = int(time_limit)

    solution = routing.SolveWithParameters(params)
    if solution is None:
        raise RuntimeError("OR-Tools no encontró solución; revisa capacidad y número de vehículos")

    routes = []
    for v in range(n_vehicles):
        idx, route = routing.Start(v), []
        while not routing.IsEnd(idx):
            route.append(manager.IndexToNode(idx))
            idx = solution.Value(routing.NextVar(idx))
        route.append(0)
        if len(route) > 2:
            routes.append(route)
    return routes


def plan(deliveries, city=None, n_stops=None, n_vehicles=None, capacity=None, time_limit=None):
    """Resuelve el plan para una ciudad y compara contra el reparto por zonas."""
    cfg = CFG["vrp"]
    city = city or cfg["city"]
    n_stops = n_stops or cfg["n_stops"]
    n_vehicles = n_vehicles or cfg["n_vehicles"]

    stops = select_stops(deliveries, city=city, n_stops=n_stops)
    depot_coords = cfg["depot"] if city == cfg["city"] else {
        "lat": float(stops["lat"].median()),
        "lng": float(stops["lng"].median()),
    }
    if capacity is None:
        capacity = (
            cfg["vehicle_capacity"]
            if (city, len(stops), n_vehicles) == (cfg["city"], cfg["n_stops"], cfg["n_vehicles"])
            else int(np.ceil(len(stops) / n_vehicles)) + 3
        )

    depot = pd.DataFrame([{"order_id": "depot", **depot_coords}])
    nodes = pd.concat([depot, stops], ignore_index=True)
    matrix = distance_matrix(nodes["lat"], nodes["lng"])

    base = baseline_routes(nodes["lat"], nodes["lng"], n_vehicles, capacity)
    opt = solve_vrp(matrix, n_vehicles, capacity, time_limit=time_limit)

    extra = [c for c in ("product_category", "weight_kg", "price") if c in nodes.columns]
    rows = []
    for scenario, routes in (("baseline", base), ("optimizado", opt)):
        for v, route in enumerate(routes):
            for seq, node in enumerate(route):
                row = {
                    "scenario": scenario,
                    "vehicle": v + 1,
                    "seq": seq,
                    "order_id": nodes.loc[node, "order_id"],
                    "lat": nodes.loc[node, "lat"],
                    "lng": nodes.loc[node, "lng"],
                    "leg_km": 0.0 if seq == 0 else matrix[route[seq - 1], node] / 1000,
                }
                for col in extra:
                    row[col] = nodes.loc[node, col]
                rows.append(row)

    summary = {
        "city": city,
        "n_stops": len(stops),
        "n_vehicles_baseline": len(base),
        "n_vehicles_optimized": len(opt),
        "vehicle_capacity": capacity,
        "baseline_km": sum(route_length(matrix, r) for r in base) / 1000,
        "optimized_km": sum(route_length(matrix, r) for r in opt) / 1000,
    }
    summary["savings_pct"] = 100 * (1 - summary["optimized_km"] / summary["baseline_km"])
    return pd.DataFrame(rows), summary
