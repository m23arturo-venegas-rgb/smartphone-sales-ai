# SmartphoneSales AI — Sistema Inteligente de Análisis y Predicción de Ventas de Smartphones

**Proyecto final · Ingeniería en Desarrollo y Gestión de Software · UTBIS Puebla**

> Convención del documento: **[Hecho]** = verificado y con fuente o evidencia de ejecución; **[Hipótesis]** =
> supuesto del proyecto por validar; **[Pendiente]** = se medirá durante la evaluación. Todas las métricas
> reportadas provienen de **datos sintéticos** y no son resultados de ventas reales.

## 1. Resumen ejecutivo
Se construyó una plataforma funcional en Python que analiza ventas históricas de smartphones y pronostica unidades
por marca, modelo y mes (horizonte de 1 a 3 meses). Incluye ETL con trazabilidad, comparación de modelos con
validación temporal, API REST (FastAPI), dashboard (Streamlit), registro de experimentos (MLflow), monitoreo de
deriva y scripts de despliegue para AWS. Tras investigar 31 fuentes **no se encontró un dataset público verificable
de ventas reales por modelo** [Hecho, `data_sources.md`]; por decisión del usuario, el sistema se probó con datos
sintéticos etiquetados y quedó preparado para importar el POS real de un comercio de Puebla sin cambiar código.

## 2. Introducción
El mercado de smartphones en México está concentrado en pocas marcas (Samsung, Motorola, Xiaomi, Apple, OPPO,
según notas públicas de envíos de Counterpoint y Omdia) [Hecho, fuentes C6 y C9]. Los pequeños comercios compiten
con cadenas que tienen herramientas de planeación. Este proyecto explora si una herramienta de analítica predictiva
accesible puede apoyar su planeación de compras.

## 3. Planteamiento del problema
Un pequeño comercio debe decidir mes a mes qué modelos y cuántas unidades comprar. Comprar de más inmoviliza
capital en equipos que se deprecian rápido; comprar de menos genera faltantes de los modelos demandados.
- Sobreinventario y capital inmovilizado [Hipótesis].
- Faltantes de modelos demandados [Hipótesis].
- Compras basadas solo en intuición [Hipótesis].
- Dificultad para comparar marcas y modelos [Hipótesis].
- Pérdida de oportunidades comerciales [Hipótesis].

No existe, en las fuentes revisadas, una medición publicada de estas consecuencias en Puebla; se validarán con
el comercio participante [Pendiente].

## 4. Justificación territorial
- Puebla figura entre las entidades con más unidades económicas de comercio al por menor (sector SCIAN 46) en el
  DENUE; un resumen de búsqueda del 2026-12-06 reporta 181 208 unidades [Pendiente de verificar directamente en
  INEGI/DataMéxico].
- La rama SCIAN 4662 (comercio al por menor de equipo de cómputo, teléfonos y otros aparatos de comunicación)
  agrupa a los comercios objetivo; DataMéxico reporta ~48 700 unidades a nivel nacional (DENUE, mayo de 2026)
  [Pendiente de verificar; la cifra de Puebla debe consultarse en el DENUE con estado 21 y SCIAN 4662].
- Los comercios de esta escala rara vez cuentan con analistas o software de pronóstico [Hipótesis].

## 5. Objetivos
**General:** desarrollar una plataforma reproducible y desplegable en AWS que analice ventas históricas de
smartphones y genere pronósticos mensuales por marca y modelo para apoyar la planeación de inventario de
pequeños comercios de Puebla.

**Específicos:**
1. Identificar y documentar fuentes de datos con su procedencia y licencia. ✔
2. Implementar un ETL con validación, limpieza, agregación y trazabilidad. ✔
3. Entrenar y comparar modelos contra baselines con validación temporal. ✔ (datos sintéticos)
4. Exponer el sistema mediante una API segura y un dashboard en español. ✔
5. Integrar MLOps (seguimiento de experimentos y monitoreo de deriva). ✔
6. Desplegar en AWS EC2 con almacenamiento en S3. ✔
7. Validar con datos POS reales y con usuarios. [Pendiente]

## 6. Marco conceptual
- *Sell-through*, *sell-in*, *shipments* (ver `data_sources.md` §1).
- Pronóstico directo multi-horizonte; modelo global entre series.
- Baselines: ingenuo, estacional ingenuo, media móvil.
- Ensambles de árboles: Random Forest, Histogram Gradient Boosting, XGBoost.
- Métricas: MAE, RMSE, WAPE, sMAPE, MAPE (sin ceros), R²; cobertura de intervalos.
- Validación de origen rodante (*rolling-origin backtesting*) y fuga de información (*data leakage*).
- MLOps: versionado de modelos y datos, registro de experimentos, deriva (PSI).

## 7. Criterio SEAES y evidencia de vinculación
**Rector: Innovación social.** Llevar analítica predictiva, usualmente reservada a grandes cadenas, a un pequeño
comercio local mediante una herramienta abierta y de bajo costo.
**Complementario: Responsabilidad social.** Uso ético de datos (autorización, anonimización, transparencia sobre
datos sintéticos e incertidumbre).

| Indicador evaluable | Cómo se medirá | Estado |
|---|---|---|
| Error del pronóstico (WAPE, MAE) vs baseline | Backtest y prueba con POS real | [Pendiente] (hoy solo sintético) |
| % de periodos con faltantes | Registros de faltantes del comercio, si los proporciona | [Pendiente] |
| Variación del inventario excedente | Comparación antes/después, si hay datos | [Pendiente] |
| Utilidad percibida y facilidad de uso | Cuestionario (p. ej. SUS) con el personal del comercio | [Pendiente] |

No se declara ningún impacto logrado.

## 8. Fuentes y procedencia de datos
Ver `reports/data_sources.md` (31 fuentes evaluadas, consulta del 2026-12-06). Decisión del usuario: **opción 3**
(demo sintética etiquetada `SYNTHETIC_DEMO`) con arquitectura lista para **POS real** (`POS_REAL`) y envíos de
fabricantes (`MARKET_SHIPMENTS`) solo como contexto, en tablas y carpetas separadas.
El contexto de mercado se cargó con **datos reales** de IDC (envíos mundiales por marca, 2024-Q4 a 2026-Q3),
transcritos literalmente de sus comunicados públicos [Hecho, `data/market_context/README.md`].

Generador sintético (`ml/etl/synthetic.py`, semilla 42): comercio ficticio con 3 sucursales ficticias, 25 modelos de
8 marcas, 2021-01 a 2026-11, ciclo de vida, estacionalidad (mayo, Buen Fin, diciembre) y promociones simuladas, más
errores de captura inyectados para probar el ETL. Ninguna de sus cifras describe el mercado real.

## 9. Metodología CRISP-DM
| Fase | Entregable |
|---|---|
| Comprensión del negocio | §3–5, §7 |
| Comprensión de los datos | `data_sources.md`, `quality_report.json` |
| Preparación | `ml/etl/`, `ml/features/` |
| Modelado | `ml/training/` |
| Evaluación | `model_results_demo.md`, `model_card.md` |
| Despliegue | `backend/`, `frontend/`, `infrastructure/` |

## 10. ETL y Data Warehouse
Extracción de CSV/Excel con mapeo flexible de encabezados → validación de tipos y campos obligatorios →
eliminación de duplicados → exclusión de devoluciones y errores de captura → derivación de precio (sin inventar) →
agregación mensual con ceros en la vida activa del modelo. Ejecución real sobre la demo [Hecho]:

| Paso | Filas |
|---|---|
| Extracción | 17 673 |
| Duplicados exactos eliminados | 88 |
| Campos obligatorios inválidos | 35 |
| Devoluciones excluidas | 52 |
| Atípicos (> 20 u.) excluidos | 3 |
| Transacciones limpias | 17 495 |
| Serie mensual (25 modelos, 69 meses) | 896 filas |

Almacenamiento por capas (local y S3: `raw/processed/curated/models/reports`) y PostgreSQL como *data mart*
(ver `architecture.md` §4).

## 11. Diseño del modelo
Modelo global de pronóstico directo: una fila por serie × mes de origen × horizonte. 21 variables construidas solo
con información disponible en el mes de origen (`data_dictionary.md` §3). Se comparan 3 baselines y 24
configuraciones de ML (8 por algoritmo) con objetivo en escala original o log1p. Selección por WAPE medio en 4
pliegues de backtest; prueba final única de 6 meses; intervalos del 80 % con cuantiles de residuos del backtest.

## 12. Evaluación y resultados reales (de la ejecución con datos sintéticos)
Fuente: `reports/model_results_demo.md` (versión `demo-20261207005157-xgboost`) [Hecho].

| Modelo | WAPE backtest | WAPE prueba | MAE prueba |
|---|---:|---:|---:|
| XGBoost (seleccionado) | 0.230 | 0.323 | 4.23 |
| Media móvil 3 (mejor baseline) | 0.295 | 0.329 | 4.30 |

- La ventaja de XGBoost se reduce en prueba (1.6 % de mejora en WAPE) frente al backtest (~22 %).
- La cobertura real del intervalo del 80 % fue del 68 % (sub-cobertura).
- El monitor de deriva detecta cambios significativos entre el periodo de entrenamiento y los meses recientes,
  coherentes con un catálogo sintético sin lanzamientos posteriores a 2024-10.

Por ser datos sintéticos, estos resultados solo demuestran que el flujo funciona; **no** estiman la precisión con
ventas reales.

## 13. Arquitectura
Ver diagramas en `reports/architecture.md` (componentes, secuencia de predicción, modelo entidad-relación).

## 14. Implementación
| Capa | Tecnología | Ubicación |
|---|---|---|
| ETL y ML | Python 3.10, pandas 2.3, NumPy 2.2, scikit-learn 1.7, XGBoost 3.1, joblib | `ml/` |
| MLOps | MLflow 3.18 (SQLite) | `mlflow.db` |
| API | FastAPI, Pydantic 2, SQLAlchemy 2, Alembic | `backend/` |
| Dashboard | Streamlit 1.65, Plotly 6 | `frontend/` |
| Nube | Boto3, scripts de aprovisionamiento, systemd | `infrastructure/`, `scripts/` |

## 15. Tecnología emergente y MLOps
**Funcional:** registro de cada candidato y del modelo final en MLflow (parámetros, métricas, artefactos, versión
de datos), versionado de modelos (`latest.json`, tabla `model_versions`), monitoreo de deriva por PSI.
**Trabajo futuro:** Model Registry de MLflow con etapas, reentrenamiento programado, alertas automáticas de
deriva, servidor MLflow compartido.

## 16. Seguridad y ética
API key con comparación en tiempo constante; API solo en localhost en producción; validación de configuración
(producción rechaza SQLite y claves débiles); logs con enmascaramiento de secretos (probado); `.gitignore` para
`.env`, llaves y datos POS; S3 privado y cifrado; ningún dato personal requerido; avisos visibles de datos
sintéticos; separación estricta de orígenes de datos.

## 17. Despliegue
Desplegado en AWS Academy (us-east-1) con autorización del usuario [Hecho, `infrastructure/aws/deployment_plan.md` §5]:
instancia t3.small Ubuntu 24.04 con PostgreSQL 16 local, API y dashboard como servicios systemd escuchando solo en
localhost, Security Group con SSH limitado a una IP /32, rol de instancia `LabRole` para S3 (sin claves) y bucket
privado y cifrado `smartphonesales-ai-data-2026`. El modelo se reentrenó dentro de la instancia (WAPE de prueba
0.323, igual a la ejecución local). Costo estimado: ≈ 0.026 USD por hora encendida + 0.053 USD/día de disco.

## 18. Pruebas
60 pruebas automatizadas con pytest (ETL, variables y fuga de información, métricas, entrenamiento y carga del
modelo, endpoints, validación de entradas, base de datos, configuración, logs, contexto de mercado, deriva, S3 con
stubs y las 9 páginas del dashboard) — **60 aprobadas**; cobertura de `ml/`, `backend/`, `infrastructure/` y
`frontend/`: 93 % (ejecución del 2026-12-06); `ruff` sin observaciones.

## 19. Limitaciones
- Sin datos reales: las métricas no indican desempeño real.
- Un solo comercio no representa al mercado de Puebla.
- Las ventas registradas subestiman la demanda cuando hubo faltantes.
- No se pronostican lanzamientos nuevos ni horizontes > 3 meses.
- Intervalos sub-calibrados en la prueba sintética.
- El acceso al dashboard en la nube requiere túnel SSH (decisión de seguridad); la IP pública cambia al reiniciar el laboratorio.

## 20. Conclusiones
El sistema cumple el flujo completo de datos → modelo → API → dashboard con trazabilidad, pruebas y controles de
honestidad sobre el origen de los datos. El principal riesgo del proyecto no es técnico sino de datos: el valor
real se podrá evaluar solo con el historial POS de un comercio participante.

## 21. Referencias
- Kaggle (API pública de metadatos), fichas listadas en `reports/data_sources.md` (consulta 2026-12-06).
- Counterpoint Research. *Mexico Smartphone Shipments Plunge 21% YoY in Q4 2022*. https://www.counterpointresearch.com/insights/mexico-smartphone-shipments-plunge-21-yoy-q4-2022/
- Telecomlead (cita a Omdia). *Mexico Smartphone Market Q2 2026*. https://telecomlead.com/smart-phone/mexico-smartphone-market-q2-2026-samsung-leads-with-30-share-as-rising-memory-costs-hit-phone-demand-127557
- DataMéxico. Perfil de la rama 4662. https://www.economia.gob.mx/datamexico/es/profile/industry/retail-trade-of-furniture-computer-equipment-and-accessories-telephones-and-other-communication-devices
- INEGI. Censos Económicos 2024, resultados definitivos Puebla. https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/ce/CE_2024_Def_Pue.pdf
- Hyndman, R. J., & Athanasopoulos, G. *Forecasting: Principles and Practice* (3.ª ed.). OTexts. https://otexts.com/fpp3/
- Documentación de scikit-learn, XGBoost, FastAPI, Streamlit, MLflow y AWS (versiones en `requirements.lock.txt`).
