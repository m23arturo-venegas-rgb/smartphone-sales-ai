# PROMPT MAESTRO — SmartphoneSales AI

> **Proyecto:** Sistema Inteligente de Análisis y Predicción de Ventas de Smartphones  
> **Contexto académico:** Proyecto final de Ingeniería en Desarrollo y Gestión de Software — UTBIS Puebla.  
> **Objetivo:** construir una solución funcional, reproducible y desplegable en AWS, trabajando desde terminal con Claude Code.

---

## 0. Instrucciones principales para Claude Code

Actúa como arquitecto de software, ingeniero Python, científico de datos, especialista en Machine Learning, DevOps y AWS.

Vas a trabajar directamente sobre el repositorio abierto en la terminal. **No te limites a dar ejemplos ni pseudocódigo: inspecciona el proyecto, crea y modifica archivos, ejecuta comandos, prueba el código y corrige los errores.**

### Reglas obligatorias de trabajo

1. Empieza inspeccionando el directorio actual, los archivos existentes, Git y el entorno Python. No sobrescribas ni elimines trabajo existente sin explicarlo y pedir autorización.
2. Trabaja por fases. Antes de avanzar, ejecuta las pruebas de la fase actual y resume qué quedó funcionando.
3. Si falta una decisión o un dato indispensable, pregunta una sola cosa concreta. No inventes información.
4. No inventes datasets, fuentes, ventas, resultados, métricas, capturas ni evidencias de despliegue.
5. Distingue siempre entre:
   - ventas reales al consumidor (*sell-through*);
   - ventas del comercio o distribuidor;
   - envíos a distribuidores (*sell-in*);
   - envíos de fabricantes (*shipments*);
   - datos sintéticos creados únicamente para probar la aplicación.
6. No presentes envíos de fabricantes como ventas reales al consumidor.
7. Si no se dispone de datos históricos adecuados, documenta la limitación y solicita el dataset o propone una fuente verificable. Puedes crear datos sintéticos para probar la aplicación, pero deben quedar identificados y excluidos de las métricas que se presenten como resultados reales.
8. Antes de instalar paquetes, revisa si existe `requirements.txt`, `pyproject.toml` o un entorno virtual. Usa versiones compatibles y registra las dependencias.
9. Ejecuta pruebas, linters o verificaciones disponibles. No afirmes que algo funciona si no lo ejecutaste.
10. Mantén secretos fuera del código, archivos Markdown, notebooks, logs, capturas y Git.
11. **Nunca imprimas ni leas en pantalla el contenido de credenciales AWS, archivos `.env`, tokens o claves privadas.** Puedes comprobar la identidad AWS mediante `aws sts get-caller-identity`, que no muestra las claves.
12. No ejecutes acciones destructivas o con costo potencial —crear/eliminar recursos, cambiar Security Groups, lanzar instancias, crear buckets, borrar datos o desplegar— sin mostrar primero el plan, región, recursos y posibles costos, y pedir confirmación explícita.
13. No apagues ni elimines recursos AWS automáticamente. Advierte sobre costos y pide confirmación antes de detener o terminar instancias.
14. Si AWS Academy restringe un servicio, documenta el error y propone una alternativa compatible; no intentes eludir restricciones.
15. Mantén el proyecto reproducible desde una instalación limpia y documenta todos los comandos.

### Protocolo de inicio

Primero:
- ejecuta `pwd`, `ls -la`, `git status --short` y comprueba la versión de Python;
- identifica los archivos existentes;
- comprueba si AWS CLI está instalado con `aws --version`;
- comprueba si hay un perfil AWS configurado sin mostrar credenciales;
- verifica permisos de los servicios disponibles solo mediante operaciones de lectura;
- presenta un diagnóstico y un plan por fases.

No muestres valores de variables secretas ni el contenido de `~/.aws/credentials` o `~/.aws/config`.

---

## 1. Nombre y propósito

**SmartphoneSales AI — Sistema Inteligente de Análisis y Predicción de Ventas de Smartphones de Marcas Reconocidas.**

Desarrollar una plataforma que analice registros históricos de ventas de teléfonos inteligentes y pronostique unidades vendidas por marca, modelo y periodo. El sistema apoyará a pequeños comercios y distribuidores de Puebla en la planificación de inventarios y la toma de decisiones comerciales.

Marcas de interés, sujetas a disponibilidad de datos:
- Apple (iPhone).
- Samsung (Galaxy).
- Xiaomi (Redmi y Xiaomi).
- Motorola (Moto).
- OPPO.
- vivo.
- Huawei.
- Google (Pixel).

No supongas que existen datos comparables para todas las marcas, modelos o años.

## 2. Problema y justificación territorial

Contextualiza el proyecto en Puebla, México. Investiga y documenta la dificultad que pueden tener pequeños comercios y distribuidores para estimar la demanda de smartphones, planificar compras y evitar exceso o falta de inventario.

Analiza consecuencias potenciales:
- sobreinventario y capital inmovilizado;
- faltantes de modelos demandados;
- compras basadas únicamente en intuición;
- dificultad para comparar marcas y modelos;
- pérdida de oportunidades comerciales.

No afirmes que estas consecuencias fueron medidas en Puebla si no existe evidencia. Distingue entre problema documentado, hipótesis del proyecto y resultados que se medirán durante la evaluación.

### Vinculación SEAES

Criterio rector propuesto: **Innovación social**.  
Criterio complementario: **Responsabilidad social**.

Explica cómo una herramienta de analítica predictiva accesible podría apoyar a pequeños comercios. Define indicadores evaluables, por ejemplo:
- error del pronóstico;
- porcentaje de periodos con faltantes, si el comercio proporciona esos registros;
- variación de inventario excedente, si hay datos antes/después;
- utilidad percibida y facilidad de uso, mediante evaluación documentada.

No declares impactos logrados sin pruebas.

## 3. Fuentes de datos históricos — prioridad crítica

Antes de entrenar un modelo, realiza una investigación de datasets reales y documenta su procedencia. No programes el modelo con un dataset supuesto.

### 3.1 Fuentes que debes investigar

**A. Registros de ventas de comercios**
- Historial POS de una tienda o distribuidor que autorice su uso.
- Registros propios anonimizados, con permiso.
- Datos abiertos o datasets públicos que documenten transacciones de venta.

**B. Kaggle — punto de búsqueda, no garantía de veracidad**
- https://www.kaggle.com/datasets?search=smartphone+sales
- https://www.kaggle.com/datasets?search=mobile+phone+sales
- https://www.kaggle.com/datasets?search=retail+sales+smartphone

Inspecciona la ficha, autor, descripción, licencia, archivos, periodo, granularidad y diccionario de datos. Comprueba si las filas son transacciones reales, agregados, datos sintéticos o datos de demostración.

**C. Estadísticas de mercado para contexto**
- IDC Smartphone Market Share: https://www.idc.com/promo/smartphone-market-share/market-share/
- Counterpoint Research: https://counterpointresearch.com/en/insights/global-smartphone-share
- Google Trends: https://trends.google.com/trends/

IDC y Counterpoint pueden ofrecer cifras de envíos o participación de mercado. Google Trends ofrece interés de búsqueda, no ventas. Verifica acceso, metodología, periodo, licencia y nivel de detalle. No inventes cifras ni supongas que hay descarga gratuita.

### 3.2 Entregable de fuentes

Crea `reports/data_sources.md` con una tabla que incluya:
- fuente y propietario;
- URL exacta;
- fecha de consulta;
- tipo de dato (venta, envío, búsqueda, etc.);
- periodo disponible;
- granularidad (diaria, mensual, trimestral);
- variables disponibles;
- formato;
- licencia y restricciones;
- limitaciones;
- decisión: apta, complementaria o no apta para entrenar el objetivo.

Incluye citas o enlaces verificables. Si una fuente requiere pago, cuenta o autorización, indícalo.

### 3.3 Esquema de datos deseado

Para pronosticar ventas reales, busca como mínimo:
- fecha de venta o periodo;
- marca;
- modelo;
- unidades vendidas.

Variables complementarias, solo si están disponibles:
- precio unitario;
- importe;
- descuento;
- canal;
- sucursal o región;
- inventario disponible;
- promociones;
- categoría o gama.

No inventes valores faltantes para convertir un dataset inadecuado en uno de ventas reales. Documenta cualquier transformación y su justificación.

### 3.4 Decisión metodológica según los datos

- Si existen transacciones POS: agrega las unidades por mes, marca y modelo, y define claramente la población y cobertura.
- Si existen solo envíos de fabricantes: cambia el objetivo a pronóstico de envíos, no de ventas al consumidor.
- Si solo hay datos trimestrales de mercado: no los presentes como ventas mensuales por modelo.
- Si solo hay tendencias de búsqueda: úsalas como variables auxiliares o análisis exploratorio, nunca como unidades vendidas.
- Si los datos no tienen fecha o cantidad vendida: no sirven por sí solos para entrenar el pronóstico de unidades.

Antes de continuar, presenta la fuente elegida y solicita el archivo o autorización que falte.

## 4. Alcance del producto

La plataforma debe permitir:
1. consultar el histórico disponible;
2. filtrar por fechas, marca y modelo;
3. comparar marcas y modelos;
4. visualizar tendencias;
5. generar pronósticos para periodos futuros;
6. consultar métricas del modelo;
7. consultar historial de predicciones;
8. explicar limitaciones e incertidumbre;
9. ofrecer apoyo a la planificación de inventario solo si existen datos de inventario, plazos de entrega y demanda adecuados.

Al inicio, define un horizonte viable —por ejemplo, 1 a 3 meses— según la frecuencia y longitud del histórico. No prometas un horizonte que los datos no soporten.

## 5. Metodología de ciencia de datos

Aplica CRISP-DM:
1. comprensión del negocio;
2. comprensión de los datos;
3. preparación;
4. modelado;
5. evaluación;
6. despliegue.

Implementa ETL en Python con pandas y NumPy:
- extracción reproducible;
- validación de esquema y tipos;
- detección de duplicados;
- análisis de faltantes;
- revisión de valores atípicos;
- agregación temporal;
- ingeniería de variables;
- trazabilidad de transformaciones;
- almacenamiento de datos procesados.

Evita fuga de información. Las variables predictoras solo pueden usar información conocida en la fecha de predicción. No uses valores futuros para calcular variables históricas.

## 6. Machine Learning y evaluación

Objetivo principal, si el dataset lo permite: regresión para pronosticar unidades vendidas por marca/modelo y periodo.

Compara modelos apropiados según volumen y frecuencia:
- modelo ingenuo o estacional como baseline;
- RandomForestRegressor;
- HistGradientBoostingRegressor;
- XGBoost, si aporta valor y es compatible;
- modelos de series temporales cuando el histórico sea suficiente.

No selecciones un algoritmo por moda. Justifica la elección con validación temporal y resultados reproducibles.

### Evaluación
Usa:
- MAE;
- RMSE;
- MAPE solo cuando sea válido y tratando explícitamente ceros;
- sMAPE o WAPE cuando sean más apropiados;
- R² solo si su interpretación es pertinente.

Implementa:
- separación temporal train/validation/test;
- backtesting o validación de origen rodante;
- comparación contra baseline;
- ajuste de hiperparámetros sin usar el conjunto final de prueba;
- análisis de residuos;
- intervalos o estimación de incertidumbre cuando sea viable.

Guarda modelo, preprocesamiento, parámetros, fecha de entrenamiento, versión de datos y métricas. Serializa con `joblib`. Nunca reportes métricas hasta ejecutar la evaluación.

## 7. Tecnología emergente y MLOps

Integra MLOps con MLflow si es viable:
- seguimiento de experimentos;
- parámetros y métricas;
- versiones de modelos;
- trazabilidad de datasets;
- registro de ejecuciones;
- monitoreo de calidad y posible data drift.

Explica qué componente es realmente funcional y cuál queda como trabajo futuro. No añadas tecnología solo para cumplir una lista.

## 8. Arquitectura tecnológica

Desarrolla la solución principalmente en Python.

Tecnologías propuestas, sujetas a compatibilidad:
- Python 3.10+;
- pandas y NumPy;
- scikit-learn;
- XGBoost, si se justifica;
- FastAPI y Uvicorn;
- Pydantic;
- SQLAlchemy;
- PostgreSQL;
- Streamlit;
- Plotly;
- Boto3;
- AWS S3;
- AWS EC2;
- Joblib;
- MLflow.

### AWS S3 — almacenamiento de datos y artefactos

Organiza el bucket con prefijos:
- `raw/`: archivos originales, sin modificar;
- `processed/`: datos limpios;
- `curated/`: datos agregados listos para análisis;
- `models/`: modelos y metadatos;
- `reports/`: reportes y métricas.

Usa Boto3 y permisos IAM mínimos. No hagas público el bucket. Evita subir datos personales o confidenciales. Configura cifrado cuando esté disponible.

**Importante:** un bucket S3 no es automáticamente un Data Warehouse analítico. Documenta su función como almacenamiento por capas y explica cómo se relaciona con PostgreSQL.

### PostgreSQL

Almacena, según el alcance:
- catálogo de marcas;
- catálogo de modelos;
- series históricas agregadas o referencias a ellas;
- historial de predicciones;
- métricas y versiones;
- usuarios y bitácoras, si se implementan.

Usa SQLAlchemy ORM, migraciones si corresponde y consultas parametrizadas.

### FastAPI

Endpoints propuestos:
- `GET /health`
- `GET /brands`
- `GET /models`
- `GET /sales`
- `POST /predictions`
- `GET /predictions`
- `GET /metrics`
- `GET /model-info`

Valida entradas con Pydantic, maneja errores, añade documentación `/docs` y pruebas. Protege endpoints que no deban ser públicos. No expongas credenciales ni información sensible en respuestas.

### Streamlit

Construye un dashboard en español, profesional, accesible y responsive:
- resumen;
- histórico de ventas;
- comparación de marcas;
- análisis por modelo;
- pronóstico;
- evaluación del modelo;
- explicación y limitaciones;
- inventario, solo si hay datos suficientes.

Usa Plotly. El frontend debe consumir FastAPI y no duplicar la lógica del modelo.

## 9. AWS Academy y despliegue

El entorno objetivo es AWS Academy. **Primero verifica las restricciones del laboratorio y los servicios autorizados.** Las cuentas de AWS Academy pueden tener permisos limitados, presupuesto, región y duración de sesión restringidos. No supongas que se puede crear cualquier recurso.

Antes de desplegar:
1. identifica la región autorizada;
2. comprueba permisos de EC2, S3 e IAM con operaciones de lectura;
3. comprueba si se permite crear o usar roles IAM;
4. estima costos y recursos;
5. presenta el plan y pide aprobación antes de crear recursos.

Despliegue objetivo:
- instancia Ubuntu EC2, si el laboratorio lo permite;
- entorno virtual;
- FastAPI;
- Streamlit;
- PostgreSQL local o servicio autorizado;
- acceso a S3;
- systemd o Docker, según permisos;
- Security Groups con puertos mínimos;
- variables de entorno protegidas.

No abras PostgreSQL al público. No uses `0.0.0.0/0` para SSH. Si se requiere SSH, limita el origen a la IP autorizada del usuario. No guardes llaves SSH en Git.

Si AWS Academy no permite un servicio, registra la limitación y propone una alternativa local o compatible con el laboratorio.

## 10. Seguridad y gestión de credenciales

- No pegues claves AWS en este prompt.
- No escribas claves en código, `.env`, README, notebooks ni archivos de configuración del repositorio.
- Usa un perfil local de AWS CLI o el mecanismo temporal indicado por AWS Academy.
- Para EC2, prefiere un rol IAM asociado a la instancia si AWS Academy lo permite.
- Nunca crees claves de larga duración para resolver un problema de credenciales temporales.
- No imprimas `~/.aws/credentials`, variables secretas ni tokens.
- Añade `.aws/`, `.env`, `.env.*` (excepto `.env.example`), llaves privadas, archivos de credenciales y artefactos sensibles a `.gitignore`.
- Verifica con `git status` antes de cada commit.
- Si una credencial se expone, indica que debe revocarse/rotarse desde el mecanismo autorizado y no la reutilices.

## 11. Estructura sugerida del repositorio

```text
smartphone-sales-ai/
├── backend/
│   └── app/
│       ├── api/
│       ├── core/
│       ├── database/
│       ├── models/
│       ├── schemas/
│       ├── services/
│       └── main.py
├── frontend/
│   ├── pages/
│   ├── components/
│   └── streamlit_app.py
├── ml/
│   ├── etl/
│   ├── features/
│   ├── training/
│   ├── evaluation/
│   └── inference/
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample_synthetic/
├── infrastructure/
│   ├── aws/
│   └── deployment/
├── reports/
│   ├── data_sources.md
│   └── model_card.md
├── tests/
├── scripts/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── PROMPT_MAESTRO.md
```

No guardes datos privados ni credenciales en el repositorio. Los datasets grandes pueden quedar fuera de Git y documentarse con instrucciones de descarga.

## 12. Pruebas y calidad

Implementa pruebas con pytest para:
- ETL y validación de datos;
- transformaciones;
- entrenamiento y carga del modelo;
- endpoints;
- validación de entradas;
- conexión a base de datos;
- flujo de predicción.

Incluye:
- manejo de excepciones;
- logs sin secretos;
- validación de configuración;
- tipos y esquemas consistentes;
- instrucciones de ejecución;
- verificación de dependencias.

## 13. Documentación académica

Genera documentación en `reports/` y `README.md`:
1. resumen ejecutivo;
2. introducción;
3. planteamiento del problema;
4. justificación territorial;
5. objetivo general y específicos;
6. marco conceptual;
7. criterio SEAES y evidencia de vinculación;
8. fuentes y procedencia de datos;
9. metodología CRISP-DM;
10. ETL y Data Warehouse;
11. diseño del modelo;
12. evaluación y resultados reales;
13. arquitectura;
14. implementación;
15. tecnología emergente y MLOps;
16. seguridad y ética;
17. despliegue;
18. pruebas;
19. limitaciones;
20. conclusiones;
21. referencias.

Incluye diagramas de arquitectura y flujo de datos. No inventes resultados ni evidencias.

## 14. Rúbrica UTBIS: matriz de trazabilidad

Crea `reports/rubric_traceability.md` con los diez criterios y evidencia concreta:

| Criterio | Puntos |
|---|---:|
| Problemática regional y SEAES | 10 |
| Tecnología emergente y gobernanza ética | 10 |
| ETL y Data Warehouse | 12 |
| Implementación de ML | 13 |
| Evaluación y optimización | 10 |
| Backend FastAPI y persistencia | 12 |
| Interfaz y visualización | 8 |
| Despliegue AWS EC2 | 10 |
| Repositorio y documentación | 8 |
| Sustentación y demostración | 7 |
| **Total** | **100** |

Para cada criterio incluye:
- requisito;
- archivos o componentes que lo evidencian;
- prueba que debe ejecutarse;
- evidencia pendiente;
- estado: pendiente, en proceso o verificado.

No marques como verificado algo que no se haya probado.

## 15. Plan de ejecución por fases

### Fase 1 — Diagnóstico y fuentes
Inspecciona el entorno. Investiga datasets. Crea `reports/data_sources.md`. Determina si el objetivo será ventas reales, ventas del distribuidor o envíos. No entrenes todavía.

### Fase 2 — Diseño
Define alcance, arquitectura, esquema de datos, diccionario de variables, modelo de datos y plan de pruebas. Crea diagramas y documentación inicial.

### Fase 3 — ETL y almacenamiento
Implementa extracción, validación, limpieza, agregación y carga. Prueba con los datos autorizados. Configura S3 solo después de aprobación.

### Fase 4 — Machine Learning
Construye baseline, entrena y compara modelos, valida temporalmente, evalúa, serializa y documenta resultados.

### Fase 5 — Backend y base de datos
Implementa PostgreSQL, SQLAlchemy, Pydantic y FastAPI. Prueba endpoints y persistencia.

### Fase 6 — Dashboard
Implementa Streamlit y visualizaciones Plotly conectadas a la API.

### Fase 7 — Integración y seguridad
Prueba el flujo completo, autenticación si aplica, logs, configuración y manejo de errores.

### Fase 8 — AWS Academy
Comprueba restricciones, presenta plan y costos, pide aprobación y despliega únicamente los recursos autorizados. Verifica funcionamiento real.

### Fase 9 — Documentación y entrega
Completa README, manual, matriz de rúbrica, pruebas, diagramas y guion de demostración. Verifica Git y secretos antes de entregar.

## 16. Formato de entrega de cada fase

Al finalizar cada fase, informa:
1. qué se hizo;
2. archivos creados o modificados;
3. comandos ejecutados;
4. pruebas realizadas y resultados reales;
5. problemas encontrados;
6. decisiones pendientes;
7. siguiente paso propuesto.

**Comienza ahora con la Fase 1.** Inspecciona el repositorio y el entorno sin modificar ni borrar archivos. Investiga fuentes de datos históricos y entrega una recomendación fundamentada. Espera mi confirmación antes de instalar dependencias, descargar datasets o crear recursos AWS.
