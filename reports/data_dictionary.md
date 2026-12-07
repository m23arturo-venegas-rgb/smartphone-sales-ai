# Diccionario de datos

## 1. Transacción canónica (salida de `ml/etl/schema.py`)

| Columna | Tipo | Obligatoria | Descripción | Sinónimos reconocidos |
|---|---|:---:|---|---|
| `sale_date` | fecha | sí | Fecha de la venta | Fecha, fecha_venta, date |
| `brand` | texto | sí | Marca normalizada (Apple, Samsung, Xiaomi, Motorola, OPPO, vivo, Huawei, Google…) | Marca, fabricante |
| `model` | texto | sí | Modelo comercial | Modelo, mobile_model, producto |
| `units` | entero > 0 | sí | Unidades vendidas en la transacción | Cantidad, unidades, units_sold, qty |
| `transaction_id` | texto | no | Folio/ticket | Folio, ticket |
| `branch` | texto | no | Sucursal | Sucursal, tienda |
| `channel` | texto | no | Canal (tienda, en línea) | Canal |
| `segment` | texto | no | Gama (baja, media, alta) | Gama, categoría |
| `unit_price` | número | no | Precio unitario (MXN) | Precio_Unitario, precio |
| `discount_pct` | número | no | Descuento (%) | Descuento_Pct |
| `amount` | número | no | Importe | Importe, total |
| `promotion` | texto | no | SI/NO | Promoción |
| `data_origin` | texto | asignada | `SYNTHETIC_DEMO` o `POS_REAL` (la asigna el ETL según el origen; si el archivo declara otro, se rechaza) | Origen_Dato |

Reglas de limpieza: duplicados exactos eliminados; filas sin fecha, marca, modelo o unidades rechazadas; unidades ≤ 0
(devoluciones) excluidas; unidades > 20 por transacción excluidas como error de captura (configurable); el precio
faltante se deriva de importe/unidades cuando es posible y, si no, queda nulo (nunca se inventa). Cada fila
descartada queda en `rejected_rows.csv` con su motivo.

## 2. Serie mensual curated (`data/curated/<origen>/monthly_sales.parquet` y tabla `monthly_sales`)

| Columna | Descripción |
|---|---|
| `period` | Primer día del mes |
| `brand`, `model`, `segment` | Identificación de la serie |
| `units` | Suma de unidades del mes (0 en meses sin ventas **dentro de la vida activa** del modelo) |
| `n_transactions` | Número de transacciones |
| `revenue` | Σ precio × unidades (MXN) |
| `avg_price` | Precio unitario promedio (nulo si no hubo ventas) |
| `promo_share` | Proporción de transacciones con promoción |

Vida activa: del primer mes con ventas al último; si el último mes con ventas está a menos de 3 meses del fin de
los datos, se extiende hasta el fin (modelo vigente). Antes del lanzamiento o tras el retiro no se rellena.

## 3. Variables del modelo (`ml/features/build.py`)

Calculadas en el mes de origen *o* para predecir el mes *o + h*:

| Variable | Definición |
|---|---|
| `horizon` | h ∈ {1, 2, 3} |
| `lag_0`, `lag_1`, `lag_2`, `lag_3`, `lag_5`, `lag_11` | Unidades en *o − k* |
| `roll_mean_3`, `roll_mean_6`, `roll_mean_12`, `roll_std_6` | Estadísticos móviles hasta *o* inclusive |
| `same_month_last_year` | Unidades en *o + h − 12* (conocidas en *o* porque h ≤ 3) |
| `model_age_months` | Meses desde la primera venta del modelo |
| `brand_units_lag_0`, `brand_share_lag_0` | Ventas de la marca en *o* y participación del modelo |
| `avg_price_lag_0`, `promo_share_lag_0` | Último precio conocido y promoción en *o* |
| `target_month_sin`, `target_month_cos` | Estacionalidad del mes objetivo (calendario conocido) |
| `brand`, `segment` | Categóricas (codificación ordinal) |
| **Objetivo** `target_units` | Unidades en *o + h* |

La prueba `tests/test_features_metrics.py::test_no_future_leakage` verifica que alterar datos posteriores a *o* no
cambia ninguna variable de *o*.

## 4. Contexto de mercado (`market_shipments`)

`source, source_url, region, period (YYYY-Qn), year, quarter, brand, shipments_millions, share_pct, data_type=MARKET_SHIPMENTS`.
