"""Pipeline completo: cargar -> limpiar -> variables -> modelo -> rutas -> SQL."""
import json
import os
import sqlite3
import sys

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count()))
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import MODELS_DIR, PROCESSED_DIR, SQL_DIR
from src.data.clean import clean_orders
from src.data.load import load_orders_table
from src.features.build_features import FEATURES, build_features
from src.models import train as T
from src.models.evaluate import evaluate, feature_importance, threshold_table
from src.optimization.vrp import plan

DB_COLUMNS = [
    "order_id", "seller_id", "customer_state", "seller_state", "customer_region",
    "customer_lat", "customer_lng", "seller_lat", "seller_lng",
    "order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date",
    "n_items", "product_category", "weight_kg", "price", "freight_value", "distance_km", "same_state", "promised_days",
    "delivery_days", "delay_days", "is_late", "purchase_month",
]


def build_database(df):
    db = PROCESSED_DIR / "delivery.db"
    db.unlink(missing_ok=True)
    with sqlite3.connect(db) as con:
        con.executescript((SQL_DIR / "01_schema.sql").read_text(encoding="utf-8"))
        out = df[DB_COLUMNS].copy()
        for c in ("order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"):
            out[c] = out[c].astype(str)
        out.to_sql("deliveries", con, if_exists="append", index=False)
        con.executescript((SQL_DIR / "03_views.sql").read_text(encoding="utf-8"))


def main():
    print("Limpiando datos")
    clean = clean_orders(load_orders_table())

    print("Construyendo variables")
    df = build_features(clean)

    print("Entrenando modelo")
    train_df, test_df = T.split(df)
    pipe = T.train(train_df)
    T.save(pipe)

    metrics = evaluate(pipe, test_df)
    metrics["n_train"], metrics["n_test"] = len(train_df), len(test_df)
    (MODELS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    threshold_table(pipe, test_df).to_csv(PROCESSED_DIR / "threshold_table.csv", index=False)
    feature_importance(pipe, test_df).to_csv(PROCESSED_DIR / "feature_importance.csv", index=False)

    df["late_probability"] = pipe.predict_proba(df[FEATURES])[:, 1]
    df["is_test"] = df.index.isin(test_df.index)
    df.to_parquet(PROCESSED_DIR / "deliveries.parquet", index=False)

    print("Optimizando rutas")
    routes, summary = plan(df)
    routes.to_parquet(PROCESSED_DIR / "route_plan.parquet", index=False)
    (PROCESSED_DIR / "route_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    build_database(df)
    print(json.dumps({"metrics": {k: v for k, v in metrics.items() if k != "confusion"}, "routes": summary}, indent=2))
    print(f"Pedidos: {len(df):,} | tardíos: {df['is_late'].mean():.1%}")


if __name__ == "__main__":
    main()
