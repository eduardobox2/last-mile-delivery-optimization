# Diccionario de datos

Tabla final: `data/processed/deliveries.parquet`, una fila por pedido entregado.

## Identificación y destino

| Columna | Descripción |
|---|---|
| `order_id` | Código hash anónimo del pedido en Olist (se combina con la categoría para identificarlo) |
| `seller_id` | Vendedor del primer ítem del pedido |
| `customer_city`, `customer_state` | Ciudad y estado (UF) del cliente |
| `seller_state` | Estado del vendedor |
| `customer_region` | Macro región de Brasil del cliente |
| `customer_lat`, `customer_lng`, `seller_lat`, `seller_lng` | Centroide del prefijo postal |

## Fechas

| Columna | Descripción |
|---|---|
| `order_purchase_timestamp` | Momento de la compra |
| `order_approved_at` | Aprobación del pago |
| `order_delivered_carrier_date` | Entrega al transportista |
| `order_delivered_customer_date` | Entrega al cliente |
| `order_estimated_delivery_date` | Fecha de entrega prometida |

## Variables construidas

| Columna | Descripción |
|---|---|
| `distance_km` | Distancia haversine entre vendedor y cliente |
| `same_state` | 1 si vendedor y cliente están en el mismo estado |
| `promised_days` | Días entre la compra y la fecha prometida |
| `promised_bdays` | Lo mismo en días hábiles (lunes a viernes) |
| `purchase_hour`, `purchase_dow`, `purchase_month` | Hora, día de la semana y mes de la compra |
| `is_peak_season` | 1 si la compra fue en noviembre o diciembre |
| `price`, `freight_value`, `n_items` | Valor del pedido, flete y cantidad de ítems |
| `product_category` | Categoría del primer ítem del pedido traducida al español |
| `weight_kg` | Peso total de los ítems en kilogramos |
| `freight_ratio` | Flete dividido por precio |

## Objetivos y resultados

| Columna | Descripción |
|---|---|
| `delivery_days` | Días reales desde la compra hasta la entrega |
| `delay_days` | Días de diferencia con la fecha prometida (positivo = tarde) |
| `is_late` | 1 si `delay_days` > 0 |
| `late_probability` | Probabilidad estimada por el modelo |
| `is_test` | 1 si el pedido pertenece al conjunto de prueba |

## Limitaciones

- Las coordenadas son del código postal, no de la dirección.
- Un pedido con varios ítems se resume con el primer vendedor.
- El modelo solo usa información disponible al comprar; las variables de entrega real se excluyen para evitar fuga de datos.
