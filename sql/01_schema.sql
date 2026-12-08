-- Una fila por pedido entregado, con variables ya calculadas
DROP TABLE IF EXISTS deliveries;

CREATE TABLE deliveries (
    order_id                       TEXT PRIMARY KEY,
    seller_id                      TEXT,
    customer_state                 TEXT,
    seller_state                   TEXT,
    customer_region                TEXT,
    customer_lat                   REAL,
    customer_lng                   REAL,
    seller_lat                     REAL,
    seller_lng                     REAL,
    order_purchase_timestamp       TEXT,
    order_delivered_customer_date  TEXT,
    order_estimated_delivery_date  TEXT,
    n_items                        INTEGER,
    product_category               TEXT,
    weight_kg                      REAL,
    price                          REAL,
    freight_value                  REAL,
    distance_km                    REAL,
    same_state                     INTEGER,
    promised_days                  REAL,
    delivery_days                  REAL,
    delay_days                     INTEGER,
    is_late                        INTEGER,
    purchase_month                 INTEGER
);

CREATE INDEX idx_deliveries_state ON deliveries (customer_state);
CREATE INDEX idx_deliveries_seller ON deliveries (seller_id);
