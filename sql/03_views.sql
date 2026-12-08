DROP VIEW IF EXISTS v_state_performance;
CREATE VIEW v_state_performance AS
SELECT customer_state, customer_region,
       COUNT(*)                       AS pedidos,
       AVG(delivery_days)             AS dias_promedio,
       AVG(promised_days)             AS dias_prometidos,
       AVG(is_late)                   AS tasa_retraso
FROM deliveries
GROUP BY customer_state, customer_region;

DROP VIEW IF EXISTS v_monthly_performance;
CREATE VIEW v_monthly_performance AS
SELECT strftime('%Y-%m', order_purchase_timestamp) AS mes,
       COUNT(*)           AS pedidos,
       AVG(delivery_days) AS dias_promedio,
       AVG(is_late)       AS tasa_retraso
FROM deliveries
GROUP BY mes;

DROP VIEW IF EXISTS v_seller_performance;
CREATE VIEW v_seller_performance AS
SELECT seller_id, seller_state,
       COUNT(*)           AS pedidos,
       AVG(distance_km)   AS distancia_promedio,
       AVG(is_late)       AS tasa_retraso
FROM deliveries
GROUP BY seller_id, seller_state;
