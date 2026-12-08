# Informe: entregas tardías en e-commerce

Base: 95,891 pedidos entregados de Olist (Brasil, 2016-2018).

## Resumen

- **6.7 %** de los pedidos llegó después de la fecha prometida.
- La mediana de entrega fue de **10.2 días**, frente a **23.2 días** prometidos: el plazo es muy conservador, y aun así hay retrasos.
- Los retrasos se concentran en **el Nordeste y en dos meses concretos**, no se reparten de forma pareja.
- Un modelo entrenado solo con datos de la compra detecta **54 %** de los retrasos con una precisión de **21 %**, tres veces la tasa base.
- En una muestra de 80 entregas en la ciudad de São Paulo, la optimización de rutas recorre **45 % menos kilómetros** que un reparto manual por zonas.

## Dónde

Estados con al menos 500 pedidos:

| Estado | Pedidos | Tardíos | Mediana de entrega |
|---|---|---|---|
| MA | 712 | 17.1 % | 19.1 días |
| CE | 1,267 | 13.5 % | 18.2 días |
| RJ | 12,285 | 12.0 % | 12.0 días |
| BA | 3,228 | 11.8 % | 16.9 días |
| SP | 40,371 | 4.4 % | 7.2 días |
| PR | 4,899 | 4.0 % | 10.4 días |

Río de Janeiro destaca: pese a estar cerca de São Paulo, su tasa de retraso es casi tres veces la de SP. Su volumen (12 mil pedidos) lo convierte en el caso de mayor impacto absoluto.

Por región, el Nordeste tiene 12.4 % de pedidos tardíos y el Sur 5.8 %.

## Cuándo

| Mes | Pedidos | Tardíos |
|---|---|---|
| Marzo 2018 | 6,967 | 18.9 % |
| Febrero 2018 | 6,510 | 14.0 % |
| Noviembre 2017 | 7,242 | 12.3 % |

Noviembre 2017 coincide con Black Friday, cuando el volumen sube por encima de lo habitual. El mes de la compra es la variable más importante del modelo.

## Distancia

| Distancia | Mediana de entrega | Tardíos |
|---|---|---|
| Hasta 100 km | 5.1 días | 4.4 % |
| 500 a 1000 km | 12.1 días | 7.0 % |
| Más de 2000 km | 18.2 días | 11.8 % |

La distancia alarga la entrega, pero el retraso crece más despacio porque el plazo prometido ya la incorpora.

## Modelo

Gradient boosting con clases balanceadas, con separación 80/20 y una semilla fija.

| Métrica | Valor |
|---|---|
| AUC | 0.784 |
| Precisión (umbral 0.60) | 21 % |
| Cobertura (umbral 0.60) | 54 % |
| Tasa base | 6.7 % |

Es un modelo útil para priorizar, no para decidir solo: de cada cinco pedidos señalados, uno llega tarde. Los retrasos dependen mucho de eventos que no se conocen al comprar, como huelgas, clima o fallas del transportista.

## Recomendaciones

1. **Revisar Río de Janeiro, Maranhão y Ceará.** Son los destinos con la tasa más alta; conviene revisar con el transportista las rutas hacia esos estados o ampliar el plazo prometido allí.
2. **Preparar la capacidad antes de los picos.** Los meses de mayor demanda concentran los retrasos; reforzar el despacho con anticipación es más barato que compensar después.
3. **Usar el modelo como lista de vigilancia.** Seguir de cerca el 10 % de pedidos con más riesgo permite avisar al cliente o reasignar antes de que el retraso ocurra.
4. **Optimizar rutas en zonas densas.** La reducción de 45 % en kilómetros en São Paulo indica margen en el reparto urbano. Debe validarse con direcciones reales y ventanas horarias.

## Limitaciones

- Las coordenadas corresponden al código postal, no a la dirección.
- Las distancias de ruta son aéreas multiplicadas por 1.3, no calles reales.
- El caso de rutas no incluye ventanas horarias ni tráfico.
- Los datos son de Brasil: sirven para entender el problema, no para trasladar cifras a Perú.
