# LINK PARA VER EL DASHBOARD https://last-mile-delivery-optimization-fg3lp33wsgdgiet2avz8mm.streamlit.app/

# Entregas tardías en e-commerce: análisis, modelo y rutas

Análisis de **95,891 pedidos reales** de Olist (Brasil, 2016-2018) para responder tres preguntas: dónde y cuándo se retrasan las entregas, si se pueden anticipar y cuánto se ahorra al ordenar mejor el reparto.

## Hallazgos

- El **6.7 %** de los pedidos llega después de la fecha prometida, aunque la mediana de entrega (10 días) es menos de la mitad del plazo prometido (23 días).
- Los retrasos se concentran en el **Nordeste** (12.4 % frente a 5.8 % en el Sur) y en **Río de Janeiro** (12.0 % frente a 4.4 % en São Paulo).
- **Marzo de 2018** tuvo 18.9 % de pedidos tardíos y **noviembre de 2017** (Black Friday), 12.3 %.
- Un modelo con datos disponibles al comprar alcanza **AUC 0.78**: detecta 54 % de los retrasos con una precisión tres veces mayor que la tasa base.
- Con OR-Tools, 80 entregas en São Paulo se recorren con **45 % menos kilómetros** que en un reparto manual por zonas.

![Retrasos por estado](reports/figures/retrasos_por_estado.png)
![Retrasos por mes](reports/figures/retrasos_por_mes.png)

Conclusiones y recomendaciones completas en [reports/informe.md](reports/informe.md).

## Por qué Brasil y no Perú

No hay datos públicos de última milla de Perú: las empresas de reparto no publican datos transaccionales. Olist es el conjunto real más completo con origen, destino y fechas prometidas y reales. Las cifras no deben trasladarse tal cual a Perú; el método sí.

## Ejecución

```bash
pip install -r requirements.txt
python scripts/download_data.py       # descarga Olist a data/raw
python scripts/run_pipeline.py        # limpieza, variables, modelo, rutas y base SQL
python scripts/make_figures.py        # gráficos del README
streamlit run app/app.py              # dashboard
pytest                                # pruebas
```

Rutas, parámetros y semilla están en [config.yaml](config.yaml).

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/` | Código reutilizable: carga, limpieza, variables, modelo, optimización, gráficos |
| `notebooks/` | Exploración, limpieza, variables, modelo, rutas y conclusiones, ejecutados en orden |
| `sql/` | Esquema, consultas de negocio y vistas (SQLite) |
| `app/` | Dashboard interactivo en Streamlit (filtros globales, simulador de riesgo y ruteo en vivo) |
| `scripts/` | Descarga y pipeline desde terminal |
| `docs/` | Diccionario de datos y preguntas de negocio |
| `reports/` | Informe y figuras |

## Método

- **Limpieza:** pedidos entregados, fechas coherentes, entregas de hasta 90 días.
- **Variables:** distancia haversine, días hábiles prometidos, categoría de producto y peso del paquete, hora, día y mes de compra, región y valor del pedido. Solo información conocida al comprar.
- **Modelo:** `HistGradientBoostingClassifier` con clases balanceadas y separación estratificada 80/20.
- **Rutas:** CVRP con capacidad en OR-Tools y búsqueda local guiada, comparado con un reparto angular por zonas.

## Limitaciones

Las coordenadas son del código postal y las distancias de ruta son aéreas por 1.3. El caso de rutas no incluye ventanas horarias ni tráfico.

## Licencia

MIT. Los datos de Olist se distribuyen bajo CC BY-NC-SA 4.0.
