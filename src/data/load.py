import pandas as pd

from src.config import CFG, RAW_DIR

DATE_COLS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]


def read_raw():
    files = CFG["data"]["files"]
    missing = [n for n in files.values() if not (RAW_DIR / n).exists()]
    if missing:
        raise FileNotFoundError(
            f"Faltan archivos en {RAW_DIR}: {missing}. Ejecuta scripts/download_data.py"
        )
    return {k: pd.read_csv(RAW_DIR / n, parse_dates=DATE_COLS if k == "orders" else None) for k, n in files.items()}


def _zip_centroids(geo):
    # Olist trae miles de puntos por prefijo postal; se resume en un centroide
    return (
        geo.groupby("geolocation_zip_code_prefix")
        .agg(lat=("geolocation_lat", "mean"), lng=("geolocation_lng", "mean"))
        .reset_index()
    )


def load_orders_table(tables=None):
    """Une pedidos, clientes, vendedores, ítems, productos y coordenadas en una fila por pedido."""
    t = tables or read_raw()
    cent = _zip_centroids(t["geolocation"])

    raw_items = t["items"]
    if "products" in t:
        raw_items = raw_items.merge(
            t["products"][["product_id", "product_category_name", "product_weight_g"]],
            on="product_id",
            how="left",
        )

    # Un pedido puede tener varios ítems: se agrega al nivel de pedido
    agg = {
        "seller_id": ("seller_id", "first"),
        "n_items": ("order_item_id", "max"),
        "price": ("price", "sum"),
        "freight_value": ("freight_value", "sum"),
    }
    if "product_category_name" in raw_items.columns:
        agg["product_category_name"] = ("product_category_name", "first")
    items = raw_items.groupby("order_id").agg(**agg).reset_index()
    if "product_weight_g" in raw_items.columns:
        weights = raw_items.groupby("order_id")["product_weight_g"].sum(min_count=1).rename("product_weight_g")
        items = items.merge(weights, on="order_id", how="left")

    df = (
        t["orders"]
        .merge(t["customers"], on="customer_id", how="left")
        .merge(items, on="order_id", how="inner")
        .merge(t["sellers"], on="seller_id", how="left")
    )
    df = df.merge(
        cent.rename(columns={"geolocation_zip_code_prefix": "customer_zip_code_prefix", "lat": "customer_lat", "lng": "customer_lng"}),
        on="customer_zip_code_prefix",
        how="left",
    ).merge(
        cent.rename(columns={"geolocation_zip_code_prefix": "seller_zip_code_prefix", "lat": "seller_lat", "lng": "seller_lng"}),
        on="seller_zip_code_prefix",
        how="left",
    )
    return df
