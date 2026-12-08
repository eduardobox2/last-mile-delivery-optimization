from src.config import CFG

KEEP_COLS = [
    "order_id", "seller_id", "customer_city", "customer_state", "seller_state",
    "customer_lat", "customer_lng", "seller_lat", "seller_lng",
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_carrier_date", "order_delivered_customer_date",
    "order_estimated_delivery_date", "n_items", "price", "freight_value",
    "product_category_name", "product_weight_g",
]


def clean_orders(df):
    """Deja solo pedidos entregados con fechas y coordenadas coherentes."""
    out = df[df["order_status"] == "delivered"].copy()
    out = out.dropna(subset=["order_delivered_customer_date", "customer_lat", "seller_lat"])

    days = (out["order_delivered_customer_date"] - out["order_purchase_timestamp"]).dt.total_seconds() / 86400
    valid = (days > 0) & (days <= CFG["data"]["max_delivery_days"])
    # La entrega no puede ser anterior a la salida del transportista
    valid &= out["order_delivered_customer_date"] >= out["order_delivered_carrier_date"]
    out = out[valid]

    out = out.drop_duplicates("order_id")
    out = out[(out["price"] > 0) & (out["freight_value"] >= 0)]
    return out[[c for c in KEEP_COLS if c in out.columns]].reset_index(drop=True)
