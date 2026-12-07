# Ficha del modelo (Model Card) — SmartphoneSales AI

> Estado: **modelo de demostración entrenado con datos SINTÉTICOS**. Las cifras de esta ficha provienen de la
> ejecución registrada en `reports/model_results_demo.md` y **no** representan el desempeño con ventas reales.

## Detalles
| Campo | Valor |
|---|---|
| Versión | `demo-20261207005157-xgboost` (activa en la BD local) |
| Tipo | Regresión, pronóstico directo multi-horizonte (1–3 meses), modelo global para todas las series |
| Algoritmo seleccionado | XGBoost (`max_depth=3`, `learning_rate=0.03`, `n_estimators=400`, `subsample=0.9`, `colsample_bytree=0.9`, objetivo en log1p) |
| Candidatos comparados | Ingenuo, estacional ingenuo, media móvil 3 (baselines); RandomForest (8 configs.); HistGradientBoosting (8); XGBoost (8) |
| Datos de entrenamiento | 25 series sintéticas (8 marcas), 2021-03 a 2026-11, 2 538 filas origen × horizonte; versión de datos `c449036ed7b47479` |
| Artefacto | `models/demo/<versión>/model.joblib` (preprocesamiento + modelo + cuantiles del intervalo) |
| Seguimiento | MLflow (`mlflow.db`, experimento `smartphone-sales-forecast`) |

## Uso previsto
Apoyar a un pequeño comercio o distribuidor en la **estimación orientativa** de unidades por modelo para los
próximos 1–3 meses, junto con su criterio comercial. **No** debe usarse para decisiones automáticas de compra.

## Fuera de alcance
- Modelos sin historial (lanzamientos nuevos).
- Horizontes > 3 meses.
- Inferir demanda del mercado completo de Puebla a partir de un comercio.
- Interpretar envíos de fabricantes como ventas.

## Evaluación (datos sintéticos)
Validación: backtest de origen rodante (4 pliegues × 3 meses, 2025-06 a 2026-05) para seleccionar; prueba final
única de 6 meses (2026-06 a 2026-11).

| Métrica (prueba) | XGBoost | Mejor baseline (media móvil 3) |
|---|---:|---:|
| MAE | 4.231 | 4.301 |
| RMSE | 6.040 | 6.040 |
| WAPE | 0.323 | 0.329 |
| Cobertura real del intervalo 80 % | 0.684 | — |

Observaciones honestas:
- En backtest el modelo mejoró el WAPE del baseline en ~22 % (0.230 vs 0.295), pero en prueba solo 1.6 %. El
  periodo de prueba concentra modelos al final de su ciclo de vida sintético y el monitor de deriva reporta
  cambios significativos en `lag_0`, `roll_mean_3`, `avg_price_lag_0` y `brand_share_lag_0`.
- El intervalo del 80 % **sub-cubre** (68 %): es demasiado estrecho para el periodo de prueba. Mejora pendiente:
  calibración conformal por pliegue o cuantiles por segmento.
- Errores relativos altos en marcas de bajo volumen (Google WAPE 0.73) por la naturaleza Poisson de cantidades pequeñas.

## Consideraciones éticas
- Datos POS reales solo con autorización y anonimizados; no se almacenan datos personales de clientes.
- Cada respuesta indica `data_origin` e `is_real_data` para evitar interpretar la demo como resultado real.
- Riesgo de sesgo: las ventas registradas omiten demanda no atendida (faltantes), lo que puede perpetuar
  subinventario; se documenta como limitación.

## Mantenimiento
Reentrenar al incorporar nuevos meses (`scripts/run_etl.py` → `train_model.py` → `load_database.py`) y revisar
`scripts/check_drift.py`. Un PSI > 0.25 en variables clave sugiere reentrenar y revisar el modelo.
