# Resultados del modelo — origen `MX_NATIONAL_TRADE`

> Archivo generado automáticamente por `scripts/train_model.py` con los artefactos de la ejecución.

## Ejecución

- Versión: `mx-20261207191857-random_forest`
- Fecha de entrenamiento (UTC): 2026-12-07T19:18:57+00:00
- Versión de datos (SHA-256 de archivos fuente): `c484b461621a8538`
- Histórico: 2015-01-01 a 2026-08-01 · 1 series · 414 filas (origen × horizonte)
- Estrategia: direct multi-horizon, modelo global por todas las series; horizonte máximo 3 meses
- Pliegues de backtest (mes objetivo): [['2025-03-01', '2025-05-01'], ['2025-06-01', '2025-08-01'], ['2025-09-01', '2025-11-01'], ['2025-12-01', '2026-02-01']]
- Inicio de prueba: 2026-03-01
- MLflow: run 178d15c1a2a9408096284c9299014197

## Comparación de candidatos (backtest de origen rodante, mejor configuración por algoritmo)

| Algoritmo | Baseline | WAPE | MAE | RMSE | sMAPE | σ WAPE entre pliegues | Parámetros |
|---|---|---:|---:|---:|---:|---:|---|
| random_forest | no | 0.111 | 254257.490 | 327654.164 | 0.118 | 0.076 | `{"log_target": true, "max_depth": null, "min_samples_leaf": 1, "n_estimators": 300}` |
| xgboost | no | 0.117 | 268432.431 | 329787.019 | 0.125 | 0.054 | `{"colsample_bytree": 0.9, "learning_rate": 0.03, "log_target": true, "max_depth": 3, "n_estimators": 400, "subsample": 0.9}` |
| hist_gradient_boosting | no | 0.121 | 276502.394 | 375958.385 | 0.127 | 0.048 | `{"l2_regularization": 1.0, "learning_rate": 0.05, "log_target": true, "max_iter": 300, "max_leaf_nodes": 15}` |
| moving_average_3 | sí | 0.192 | 439621.648 | 529064.796 | 0.193 | 0.085 | `{}` |
| naive_last | sí | 0.203 | 464093.944 | 551684.462 | 0.208 | 0.055 | `{}` |
| seasonal_naive | sí | 0.219 | 501138.250 | 598754.976 | 0.212 | 0.113 | `{}` |

**Modelo seleccionado:** `random_forest` con `{'log_target': True, 'max_depth': None, 'min_samples_leaf': 1, 'n_estimators': 300}` (menor WAPE medio en backtest).

## Evaluación final en prueba (una sola vez, sin usarse para decisiones)

| Métrica | Modelo seleccionado | Mejor baseline (moving_average_3) |
|---|---:|---:|
| MAE (unidades) | 271607.826 | 151847.685 |
| RMSE (unidades) | 343812.422 | 209916.041 |
| WAPE | 0.141 | 0.079 |
| sMAPE | 0.129 | 0.076 |
| MAPE (solo y≠0) | 0.143 | 0.081 |
| R² | -3.983 | -0.858 |
| Observaciones con y=0 excluidas del MAPE | 0 | 0 |
| Cobertura del intervalo 80 % | 0.778 | — |
| n | 18 | 18 |

Mejora de WAPE frente al mejor baseline: **-78.9 %**.

### Por horizonte

| Horizonte | MAE | WAPE | n |
|---:|---:|---:|---:|
| 1 | 269419.811 | 0.140 | 6 |
| 2 | 289668.011 | 0.150 | 6 |
| 3 | 255735.656 | 0.132 | 6 |

### Por marca

| Marca | MAE | WAPE | n |
|---|---:|---:|---:|
| México | 271607.826 | 0.141 | 18 |

## Análisis de residuos (prueba; residuo = real − pronóstico)

- Sesgo medio: -224430.913 unidades; mediana: -174900.918
- Desviación estándar: 268007.841
- Proporción de sobrepronóstico: 0.833
- Autocorrelación lag-1 media por serie: 0.391

## Importancia por permutación (aumento de MAE en prueba)

| Variable | Importancia |
|---|---:|
| roll_mean_6 | 8141.7583 |
| lag_5 | 1552.4999 |
| lag_11 | 884.0746 |
| lag_0 | 661.0029 |
| roll_mean_3 | 595.9128 |
| horizon | 109.9913 |
| brand_share_lag_0 | 0.0000 |
| promo_share_lag_0 | 0.0000 |
| brand | 0.0000 |
| segment | 0.0000 |

## Interpretación y límites

- El modelo de producción se reentrena con todo el histórico usando el algoritmo y los hiperparámetros seleccionados; las métricas de prueba corresponden a su gemelo entrenado sin el periodo de prueba.
- Los intervalos del 80 % son empíricos (residuos del backtest); su cobertura real en prueba se informa arriba.
