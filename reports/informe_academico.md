# SmartphoneSales AI — Sistema Inteligente de Análisis y Predicción de Ventas de Smartphones

**Proyecto final · Ingeniería en Desarrollo y Gestión de Software · UTBIS Puebla**

> Convención del documento: **[Hecho]** = verificado y con fuente o evidencia de ejecución; **[Hipótesis]** =
> supuesto del proyecto por validar; **[Pendiente]** = se medirá durante la evaluación. Las métricas del modelo
> publicado provienen de la **serie nacional real** de México (UN Comtrade, importaciones netas de teléfonos móviles);
> es un indicador de oferta (*sell-in*), no venta al consumidor.

## 1. Resumen ejecutivo
Se construyó y desplegó en AWS una plataforma en Python que pronostica a 1–3 meses el **mercado nacional de teléfonos
móviles en México** con datos oficiales reales: las importaciones netas mensuales (importaciones − exportaciones) que
México reporta a UN Comtrade, de 2015-01 a 2026-08 [Hecho]. Incluye ETL con trazabilidad, comparación de modelos con
validación temporal, API REST (FastAPI), dashboard (Streamlit), registro de experimentos (MLflow), monitoreo de deriva
y despliegue en AWS. No existen datos públicos reales de ventas por marca o modelo [Hecho, `data_sources.md`]; por eso,
por decisión del usuario (2026-12-07), se pronostica el total nacional. El modelo seleccionado (Random Forest) ganó en
validación pero falló en la prueba final ante la caída del mercado de 2026 (§12): es el hallazgo principal. La
arquitectura conserva, separados, un origen para el POS de un comercio y una demo sintética usada solo en pruebas.

## 2. Introducción
El mercado de smartphones en México está concentrado en pocas marcas (Samsung, Motorola, Xiaomi, Apple, OPPO,
según notas públicas de envíos de Counterpoint y Omdia) [Hecho, fuentes C6 y C9]. Los pequeños comercios compiten
con cadenas que tienen herramientas de planeación. Este proyecto explora si una herramienta de analítica predictiva
accesible puede apoyar su planeación de compras.

## 3. Planteamiento del problema
Distribuidores y comercios de celulares deciden mes a mes cuánto comprar sin una referencia confiable del volumen
del mercado nacional. Comprar de más inmoviliza capital en equipos que se deprecian rápido; comprar de menos genera
faltantes.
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
**General:** desarrollar una plataforma reproducible y desplegable en AWS que pronostique mensualmente el mercado
nacional de teléfonos móviles en México con datos públicos verificables, como referencia para la planeación de
compras de comercios locales.

**Específicos:**
1. Identificar y documentar fuentes de datos con su procedencia y licencia. ✔
2. Implementar un ETL con validación, limpieza, agregación y trazabilidad. ✔
3. Entrenar y comparar modelos contra baselines con validación temporal. ✔ (serie nacional real)
4. Exponer el sistema mediante una API segura y un dashboard en español. ✔
5. Integrar MLOps (seguimiento de experimentos y monitoreo de deriva). ✔
6. Desplegar en AWS EC2 con almacenamiento en S3. ✔
7. Corregir la falla ante cambios de nivel y validar con meses nuevos y con usuarios. [Pendiente]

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
fuentes, límites de la serie de oferta e incertidumbre).

| Indicador evaluable | Cómo se medirá | Estado |
|---|---|---|
| Error del pronóstico (WAPE, MAE) vs baseline | Backtest y prueba con la serie nacional | [Hecho] el modelo no superó al baseline en la prueba (§12) |
| % de periodos con faltantes | Registros de faltantes del comercio, si los proporciona | [Pendiente] |
| Variación del inventario excedente | Comparación antes/después, si hay datos | [Pendiente] |
| Utilidad percibida y facilidad de uso | Cuestionario (p. ej. SUS) con el personal del comercio | [Pendiente] |

No se declara ningún impacto logrado.

## 8. Fuentes y procedencia de datos
Ver `reports/data_sources.md` (31 fuentes evaluadas, consulta del 2026-12-06) y `data/raw/mx_national/README.md`.
El 2026-12-06 el usuario eligió una demo sintética con arquitectura lista para POS; el 2026-12-07 pidió pronosticar
**ventas nacionales de México con datos reales**. Como no hay datos públicos por marca o modelo, eligió la serie
mensual oficial de comercio exterior y retirar la demo del dashboard. Orígenes, en tablas y carpetas separadas:

| Origen | Contenido | Uso |
|---|---|---|
| `MX_NATIONAL_TRADE` | UN Comtrade, reportante México: importaciones y exportaciones de teléfonos móviles (8517.12 hasta 2022-11; 8517.13 y 8517.14 desde 2022-12), unidades y USD, 2015-01 a 2026-08 | Entrena el modelo publicado |
| `MARKET_SHIPMENTS` | Envíos mundiales por marca, IDC, 2024-Q4 a 2026-Q3 | Solo contexto |
| `SYNTHETIC_DEMO` | Comercio ficticio | Solo pruebas automáticas |
| `POS_REAL` | POS de un comercio con autorización | Listo, sin archivo |

Validación externa de la serie nacional: el primer trimestre de 2025 suma 6.59 millones de unidades netas; IDC
reportó 7 millones de envíos a México en ese trimestre [Hecho].
El contexto de mercado se cargó con **datos reales** de IDC (envíos mundiales por marca, 2024-Q4 a 2026-Q3),
transcritos literalmente de sus comunicados públicos [Hecho, `data/market_context/README.md`].

Generador sintético (`ml/etl/synthetic.py`, semilla 42; solo pruebas): comercio ficticio con 3 sucursales ficticias, 25 modelos de
8 marcas, 2021-01 a 2026-11, ciclo de vida, estacionalidad (mayo, Buen Fin, diciembre) y promociones simuladas, más
errores de captura inyectados para probar el ETL. Ninguna de sus cifras describe el mercado real.

## 9. Metodología CRISP-DM
| Fase | Entregable |
|---|---|
| Comprensión del negocio | §3–5, §7 |
| Comprensión de los datos | `data_sources.md`, `quality_report.json` |
| Preparación | `ml/etl/`, `ml/features/` |
| Modelado | `ml/training/` |
| Evaluación | `model_results_mx.md`, `model_card.md` |
| Despliegue | `backend/`, `frontend/`, `infrastructure/` |

## 10. ETL y Data Warehouse
**Serie nacional** (`ml/etl/mx_national.py`) [Hecho]: 360 registros de Comtrade → filtro de fracciones y flujos
→ validación de unidades (2 registros con la cantidad solo en el campo alterno `altQty`, usados y documentados) →
neto mensual = importaciones − exportaciones → 140 meses consecutivos, sin huecos. El ETL se detiene si falta un mes,
si una cantidad no está en unidades o si un mes tiene más exportaciones que importaciones: no inventa valores.

**POS o demo** (`ml/etl/pipeline.py`): extracción de CSV/Excel con mapeo flexible de encabezados → validación de tipos y campos obligatorios →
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
Pronóstico directo: una fila por serie × mes de origen × horizonte (con la serie nacional: 1 serie, 414 filas de
entrenamiento). 21 variables construidas solo con información disponible en el mes de origen
(`data_dictionary.md` §3); con la serie nacional, el precio es el valor unitario de importación en USD. Se comparan 3 baselines y 24
configuraciones de ML (8 por algoritmo) con objetivo en escala original o log1p. Selección por WAPE medio en 4
pliegues de backtest; prueba final única de 6 meses; intervalos del 80 % con cuantiles de residuos del backtest.

## 12. Evaluación y resultados (serie nacional real)
Fuente: `reports/model_results_mx.md` (versión local `mx-20261207191857-random_forest`; el servidor reentrenó
`mx-20261207192330-random_forest` con métricas idénticas) [Hecho]. Backtest: 4 pliegues de 3 meses, de 2025-03 a
2026-02. Prueba única: 2026-03 a 2026-08 (18 pronósticos).

| Modelo | WAPE backtest | WAPE prueba | MAE prueba (unidades/mes) |
|---|---:|---:|---:|
| Random Forest (seleccionado; 300 árboles, objetivo log1p) | 0.111 | 0.141 | 271 608 |
| Media móvil 3 (mejor baseline en prueba) | 0.192 | 0.079 | 151 848 |

- En validación, los tres algoritmos de ML superaron claramente a los baselines (WAPE 0.111–0.121 vs 0.192–0.219).
- En la prueba, el modelo **sobrepronosticó en 15 de 18 casos** (sesgo medio −224 431 unidades): el mercado cayó en
  2026 (Counterpoint reporta −26 % interanual en el tercer trimestre por la escasez de chips de memoria) y el modelo
  siguió esperando el patrón de años anteriores. El baseline de media móvil se adapta más rápido a cambios de nivel.
- Cobertura real del intervalo del 80 %: 78 %. R² de prueba negativo (−3.98), porque la variación dentro de 6 meses
  es pequeña frente al error sistemático.
- La selección se hizo antes de ver la prueba y no se cambió después, para no invalidar la evaluación. El modelo
  publicado se reentrenó con todos los meses; su pronóstico para 2026-09 a 2026-11 (2.52, 2.41 y 2.38 millones) queda
  por encima de los meses recientes (1.6–2.1 millones) y probablemente es alto [Pendiente de contrastar cuando
  Comtrade publique esos meses].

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
`.env`, llaves y datos POS; S3 privado y cifrado; ningún dato personal requerido; la fuente de los datos se indica
en cada página y en cada respuesta de la API; separación estricta de orígenes de datos.

## 17. Despliegue
Desplegado en AWS Academy (us-east-1) con autorización del usuario [Hecho, `infrastructure/aws/deployment_plan.md` §5]:
instancia t3.small Ubuntu 24.04 con PostgreSQL 16 local, API y dashboard como servicios systemd escuchando solo en
localhost, Security Group con SSH limitado a una IP /32, rol de instancia `LabRole` para S3 (sin claves) y bucket
privado y cifrado `smartphonesales-ai-data-2026`. El 2026-12-07 se publicó el origen nacional (`DATA_SOURCE=mx`): el
modelo se reentrenó dentro de la instancia con métricas idénticas a la ejecución local y el dashboard quedó en
https://3-80-56-149.nip.io (la dirección cambia al reiniciar el laboratorio). Costo estimado: ≈ 0.026 USD por hora encendida + 0.053 USD/día de disco.

## 18. Pruebas
72 pruebas automatizadas con pytest (ETL de comercio y nacional, variables y fuga de información, métricas,
entrenamiento y carga del modelo, endpoints, validación de entradas, base de datos, configuración, logs, contexto de
mercado, deriva, S3 con stubs y las páginas del dashboard en sus dos modos) — **72 aprobadas**; cobertura de `ml/`,
`backend/`, `infrastructure/` y `frontend/`: 92 % (ejecución del 2026-12-07); `ruff` sin observaciones.

## 19. Limitaciones
- La serie mide oferta (importaciones netas), no venta al consumidor; el inventario en tránsito separa ambos números.
- Sin desglose por marca ni por modelo: no existen datos públicos reales con ese detalle.
- El modelo seleccionado no se adapta a cambios bruscos de nivel (falló en la prueba de 2026).
- Comtrade puede revisar los meses recientes; hay que volver a descargar antes de reentrenar.
- No se pronostican horizontes > 3 meses ni se usan variables externas (tipo de cambio, aranceles).
- La IP pública del dashboard cambia al reiniciar el laboratorio.

## 20. Conclusiones
El sistema cumple el flujo completo de datos → modelo → API → dashboard con datos nacionales reales, trazabilidad,
pruebas y controles de honestidad sobre el origen de los datos. La evaluación con datos reales mostró que la selección
por validación no bastó ante un cambio brusco del mercado: el siguiente trabajo es incorporar variables de nivel
reciente y evaluarlas en una ventana nueva (2026-09 a 2026-11).

## 21. Referencias
- UN Comtrade (Naciones Unidas). Datos de comercio exterior mensuales, reportante México, HS 8517.12/13/14; acceso público de consulta. https://comtradeplus.un.org (descarga del 2026-12-07).
- IDC vía Dinero en Imagen. *¿Ya nadie quiere un celular nuevo? Las ventas caen en México* (7 millones de unidades en 2025-Q1). https://www.dineroenimagen.com/hacker/ya-nadie-quiere-un-celular-nuevo-las-ventas-caen-en-mexico
- Counterpoint Research vía Yahoo Noticias. *Los envíos de smartphones en México cayeron 26% en el tercer trimestre de 2026*. https://es-us.noticias.yahoo.com/env%C3%ADos-smartphones-m%C3%A9xico-cayeron-26-152303339.html
- Kaggle (API pública de metadatos), fichas listadas en `reports/data_sources.md` (consulta 2026-12-06).
- Counterpoint Research. *Mexico Smartphone Shipments Plunge 21% YoY in Q4 2022*. https://www.counterpointresearch.com/insights/mexico-smartphone-shipments-plunge-21-yoy-q4-2022/
- Telecomlead (cita a Omdia). *Mexico Smartphone Market Q2 2026*. https://telecomlead.com/smart-phone/mexico-smartphone-market-q2-2026-samsung-leads-with-30-share-as-rising-memory-costs-hit-phone-demand-127557
- DataMéxico. Perfil de la rama 4662. https://www.economia.gob.mx/datamexico/es/profile/industry/retail-trade-of-furniture-computer-equipment-and-accessories-telephones-and-other-communication-devices
- INEGI. Censos Económicos 2024, resultados definitivos Puebla. https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/ce/CE_2024_Def_Pue.pdf
- Hyndman, R. J., & Athanasopoulos, G. *Forecasting: Principles and Practice* (3.ª ed.). OTexts. https://otexts.com/fpp3/
- Documentación de scikit-learn, XGBoost, FastAPI, Streamlit, MLflow y AWS (versiones en `requirements.lock.txt`).
