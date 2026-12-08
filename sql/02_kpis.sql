-- Resumen general
SELECT COUNT(*)                          AS pedidos,
       ROUND(AVG(delivery_days), 1)      AS dias_promedio,
       ROUND(AVG(promised_days), 1)      AS dias_prometidos,
       ROUND(100.0 * AVG(is_late), 1)    AS pct_tardios
FROM deliveries;

-- Retrasos por estado de destino
SELECT customer_state,
       COUNT(*)                          AS pedidos,
       ROUND(AVG(delivery_days), 1)      AS dias_promedio,
       ROUND(100.0 * AVG(is_late), 1)    AS pct_tardios,
       ROUND(AVG(CASE WHEN is_late = 1 THEN delay_days END), 1) AS dias_de_atraso_promedio
FROM deliveries
GROUP BY customer_state
HAVING COUNT(*) >= 100
ORDER BY pct_tardios DESC;

-- Retrasos por mes
SELECT strftime('%Y-%m', order_purchase_timestamp) AS mes,
       COUNT(*)                                    AS pedidos,
       ROUND(100.0 * AVG(is_late), 1)              AS pct_tardios
FROM deliveries
GROUP BY mes
ORDER BY mes;

-- Efecto de la distancia
SELECT CASE WHEN distance_km < 300  THEN '1. menos de 300 km'
            WHEN distance_km < 1000 THEN '2. 300 a 1000 km'
            WHEN distance_km < 2000 THEN '3. 1000 a 2000 km'
            ELSE                         '4. más de 2000 km' END AS tramo,
       COUNT(*)                          AS pedidos,
       ROUND(AVG(delivery_days), 1)      AS dias_promedio,
       ROUND(100.0 * AVG(is_late), 1)    AS pct_tardios
FROM deliveries
GROUP BY tramo
ORDER BY tramo;

-- Vendedores con más retrasos (mínimo 50 pedidos)
SELECT seller_id, seller_state, COUNT(*) AS pedidos,
       ROUND(100.0 * AVG(is_late), 1) AS pct_tardios
FROM deliveries
GROUP BY seller_id, seller_state
HAVING COUNT(*) >= 50
ORDER BY pct_tardios DESC
LIMIT 15;
