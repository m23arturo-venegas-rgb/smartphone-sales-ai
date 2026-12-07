# Resultados del modelo — origen `SYNTHETIC_DEMO`

> Archivo generado automáticamente por `scripts/train_model.py` con los artefactos de la ejecución.

> **ATENCIÓN: resultados calculados con DATOS SINTÉTICOS de demostración. No son ventas reales ni deben usarse para decisiones comerciales.**

## Ejecución

- Versión: `demo-20261207005157-xgboost`
- Fecha de entrenamiento (UTC): 2026-12-07T00:51:57+00:00
- Versión de datos (SHA-256 de archivos fuente): `c449036ed7b47479`
- Histórico: 2021-03-01 a 2026-11-01 · 25 series · 2538 filas (origen × horizonte)
- Estrategia: direct multi-horizon, modelo global por todas las series; horizonte máximo 3 meses
- Pliegues de backtest (mes objetivo): [['2025-06-01', '2025-08-01'], ['2025-09-01', '2025-11-01'], ['2025-12-01', '2026-02-01'], ['2026-03-01', '2026-05-01']]
- Inicio de prueba: 2026-06-01
- MLflow: run c394f2360ced435aa007e2babc226720

## Comparación de candidatos (backtest de origen rodante, mejor configuración por algoritmo)

| Algoritmo | Baseline | WAPE | MAE | RMSE | sMAPE | σ WAPE entre pliegues | Parámetros |
|---|---|---:|---:|---:|---:|---:|---|
| xgboost | no | 0.230 | 3.822 | 5.109 | 0.286 | 0.015 | `{"colsample_bytree": 0.9, "learning_rate": 0.03, "log_target": true, "max_depth": 3, "n_estimators": 400, "subsample": 0.9}` |
| hist_gradient_boosting | no | 0.232 | 3.858 | 5.145 | 0.290 | 0.010 | `{"l2_regularization": 1.0, "learning_rate": 0.05, "log_target": true, "max_iter": 300, "max_leaf_nodes": 15}` |
| random_forest | no | 0.234 | 3.889 | 5.147 | 0.289 | 0.018 | `{"log_target": false, "max_depth": 12, "min_samples_leaf": 5, "n_estimators": 300}` |
| moving_average_3 | sí | 0.295 | 4.915 | 6.509 | 0.342 | 0.060 | `{}` |
| naive_last | sí | 0.351 | 5.841 | 7.860 | 0.402 | 0.059 | `{}` |
| seasonal_naive | sí | 0.554 | 9.220 | 12.551 | 0.478 | 0.020 | `{}` |

**Modelo seleccionado:** `xgboost` con `{'colsample_bytree': 0.9, 'learning_rate': 0.03, 'log_target': True, 'max_depth': 3, 'n_estimators': 400, 'subsample': 0.9}` (menor WAPE medio en backtest).

## Evaluación final en prueba (una sola vez, sin usarse para decisiones)

| Métrica | Modelo seleccionado | Mejor baseline (moving_average_3) |
|---|---:|---:|
| MAE (unidades) | 4.231 | 4.301 |
| RMSE (unidades) | 6.040 | 6.040 |
| WAPE | 0.323 | 0.329 |
| sMAPE | 0.537 | 0.517 |
| MAPE (solo y≠0) | 0.397 | 0.426 |
| R² | 0.683 | 0.683 |
| Observaciones con y=0 excluidas del MAPE | 24 | 24 |
| Cobertura del intervalo 80 % | 0.684 | — |
| n | 177 | 177 |

Mejora de WAPE frente al mejor baseline: **1.6 %**.

### Por horizonte

| Horizonte | MAE | WAPE | n |
|---:|---:|---:|---:|
| 1 | 4.307 | 0.329 | 59 |
| 2 | 4.268 | 0.326 | 59 |
| 3 | 4.120 | 0.315 | 59 |

### Por marca

| Marca | MAE | WAPE | n |
|---|---:|---:|---:|
| Apple | 5.338 | 0.320 | 36 |
| Google | 1.668 | 0.730 | 21 |
| Motorola | 5.176 | 0.540 | 36 |
| OPPO | 1.954 | 0.180 | 24 |
| Samsung | 7.943 | 0.253 | 18 |
| Xiaomi | 3.857 | 0.307 | 36 |
| vivo | 1.116 | 0.149 | 6 |

## Análisis de residuos (prueba; residuo = real − pronóstico)

- Sesgo medio: -0.239 unidades; mediana: 0.568
- Desviación estándar: 6.052
- Proporción de sobrepronóstico: 0.429
- Autocorrelación lag-1 media por serie: -0.000

## Importancia por permutación (aumento de MAE en prueba)

| Variable | Importancia |
|---|---:|
| roll_mean_12 | 1.7659 |
| roll_mean_6 | 0.9309 |
| model_age_months | 0.2983 |
| same_month_last_year | 0.1197 |
| target_month_sin | 0.1133 |
| roll_mean_3 | 0.1088 |
| lag_2 | 0.1021 |
| lag_0 | 0.0631 |
| target_month_cos | 0.0594 |
| roll_std_6 | 0.0574 |

## Interpretación y límites

- El modelo de producción se reentrena con todo el histórico usando el algoritmo y los hiperparámetros seleccionados; las métricas de prueba corresponden a su gemelo entrenado sin el periodo de prueba.
- Los intervalos del 80 % son empíricos (residuos del backtest); su cobertura real en prueba se informa arriba.
- Al ser datos sintéticos generados con reglas conocidas, estas métricas solo verifican que el pipeline funciona; **no** estiman el desempeño con ventas reales.
