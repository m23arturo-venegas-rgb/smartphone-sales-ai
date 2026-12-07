# Arquitectura — SmartphoneSales AI

## 1. Vista general

```mermaid
flowchart LR
    subgraph Fuentes["Fuentes (separadas por data_origin)"]
        POS["POS real del comercio<br/>data/raw/pos/ · POS_REAL"]
        DEMO["Datos sintéticos<br/>data/sample_synthetic/ · SYNTHETIC_DEMO"]
        MKT["Envíos de fabricantes<br/>data/market_context/ · MARKET_SHIPMENTS"]
    end
    subgraph ML["Pipeline Python (ml/)"]
        ETL["ETL<br/>validación · limpieza · agregación mensual<br/>lineage.json · quality_report.json"]
        FE["Variables<br/>(sin fuga de información)"]
        TR["Entrenamiento<br/>baselines · RF · HGB · XGBoost<br/>backtest de origen rodante"]
        MON["Monitoreo<br/>PSI / calidad"]
    end
    subgraph Store["Almacenamiento"]
        FS["Capas locales<br/>processed/ · curated/ · models/"]
        S3[("S3 (data lake por capas)<br/>raw/ processed/ curated/ models/ reports/")]
        PG[("PostgreSQL / SQLite dev<br/>catálogo · ventas mensuales · predicciones<br/>versiones · métricas · bitácora")]
        MLF[("MLflow<br/>experimentos y runs")]
    end
    API["FastAPI<br/>/health /brands /models /sales<br/>/predictions /metrics /model-info"]
    UI["Streamlit + Plotly<br/>dashboard en español"]

    POS --> ETL
    DEMO --> ETL
    ETL --> FS --> FE --> TR --> FS
    TR --> MLF
    FS -. sync_s3.py .-> S3
    FS -- load_database.py --> PG
    MKT -- load_database.py --> PG
    FS --> MON
    PG --> API
    FS -- model.joblib --> API
    API --> UI
```

## 2. Flujo de una predicción

```mermaid
sequenceDiagram
    actor U as Usuario
    participant S as Streamlit
    participant A as FastAPI
    participant D as PostgreSQL
    participant M as Modelo (joblib)
    U->>S: Marca, modelo, horizonte (1–3)
    S->>A: POST /predictions + X-API-Key (desde el servidor)
    A->>A: Valida con Pydantic (422 si inválido)
    A->>D: Historial mensual de la serie (data_origin activo)
    A->>A: ¿Serie vigente? (409 si está descontinuada)
    A->>M: Variables en el último mes → pronóstico directo h=1..3
    M-->>A: Unidades + intervalo 80 %
    A->>D: INSERT predictions + audit_log
    A-->>S: JSON con data_origin, is_real_data y aviso
    S-->>U: Gráfica histórico + pronóstico + banda
```

## 3. Modelo de datos relacional

```mermaid
erDiagram
    brands ||--o{ phone_models : tiene
    phone_models ||--o{ monthly_sales : "ventas por mes"
    model_versions ||--o{ model_metrics : registra
    brands { int id PK  string name UK }
    phone_models { int id PK  int brand_id FK  string name  string segment }
    monthly_sales { int id PK  string data_origin  date period  int model_id FK  int units  int n_transactions  float revenue  float avg_price  float promo_share }
    model_versions { int id PK  string version UK  string data_origin  bool is_real_data  string algorithm  json params  string data_version  datetime trained_at  string artifact_path  bool is_active }
    model_metrics { int id PK  int model_version_id FK  string split  string name  float value }
    predictions { int id PK  datetime created_at  string request_id  string model_version  string data_origin  string brand  string model  date origin_period  date target_period  int horizon  float predicted_units  float lower_80  float upper_80 }
    market_shipments { int id PK  string data_type  string source  string source_url  string region  string period  string brand  float shipments_millions  float share_pct }
    audit_log { int id PK  datetime created_at  string event  json detail }
```

Restricciones: `UNIQUE(data_origin, period, model_id)` en `monthly_sales`; `UNIQUE(brand_id, name)` en `phone_models`.
Las migraciones están en `backend/alembic/versions/` (Alembic) y funcionan en SQLite y PostgreSQL.

## 4. S3 frente a PostgreSQL (ETL y "Data Warehouse")

| Aspecto | S3 (data lake por capas) | PostgreSQL |
|---|---|---|
| Qué guarda | Archivos: originales (`raw/`), limpios (`processed/`), agregados (`curated/`), modelos y reportes | Tablas consultables: catálogo, serie mensual curated, predicciones, versiones, métricas, bitácora |
| Para qué | Respaldo versionado, reproducibilidad, trazabilidad de artefactos | Servir la API con consultas parametrizadas e integridad referencial |
| ¿Es un Data Warehouse? | **No**: no ejecuta consultas analíticas por sí solo | Cumple el rol de *data mart* pequeño (modelo en estrella simplificado: hecho `monthly_sales`, dimensiones `brands`/`phone_models`) |

Un Data Warehouse analítico (p. ej. Redshift o Athena sobre S3) sería trabajo futuro y solo se justificaría con
varios comercios y grandes volúmenes.

## 5. Decisiones de diseño

| Decisión | Justificación |
|---|---|
| Pronóstico directo multi-horizonte con un modelo global | Pocas observaciones por serie (≤ 69 meses); un modelo global comparte información entre modelos y marcas. El horizonte entra como variable. |
| Selección por WAPE en backtest | Robusta ante ceros y comparable entre series de distinta escala. |
| Intervalos por cuantiles empíricos de residuos (escala log) | Simple, sin supuestos de normalidad; la cobertura real se mide en prueba. |
| `data_origin` en cada fila y respuesta | Evita presentar datos sintéticos o envíos como ventas reales. |
| API en 127.0.0.1 y Streamlit como único puerto público | Mínima superficie expuesta; la API key nunca llega al navegador. |
| SQLite en desarrollo, PostgreSQL en producción | El código es el mismo (SQLAlchemy + Alembic); la configuración de producción rechaza SQLite. |
| Registro opcional en MLflow | Si MLflow falla, el entrenamiento continúa y lo reporta (no es un punto único de fallo). |
