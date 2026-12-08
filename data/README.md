# Datos

## Fuente

**Brazilian E-Commerce Public Dataset by Olist** (2016-2018): unos 100 mil pedidos reales de una plataforma de e-commerce de Brasil, con fechas de compra, envío, entrega y entrega prometida, más coordenadas por código postal de clientes y vendedores.

- Original: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- Licencia: CC BY-NC-SA 4.0

No existe un dataset público equivalente de última milla para Perú: las empresas de reparto locales no publican datos transaccionales. Olist es el conjunto real más completo que permite medir retrasos de entrega con origen y destino.

## Descarga

```bash
python scripts/download_data.py                  # espejo público, sin cuenta
python scripts/download_data.py --source kaggle  # desde Kaggle (requiere kaggle.json)
```

Se guardan en `data/raw/` cinco archivos: pedidos, clientes, vendedores, ítems y geolocalización. Esa carpeta no se sube a GitHub y nunca se modifica.

## Carpetas

| Carpeta | Contenido |
|---|---|
| `raw/` | Archivos originales |
| `interim/` | Pedidos ya limpiados |
| `processed/` | Tabla final con variables y predicciones, plan de rutas, métricas y base SQLite |
