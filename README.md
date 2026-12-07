# SmartphoneSales AI

Sistema de análisis y pronóstico del **mercado nacional de teléfonos móviles en México** con datos reales,
pensado como referencia de compras para comercios y distribuidores. Proyecto final — Ingeniería en Desarrollo y
Gestión de Software, UTBIS Puebla.

> **Datos del modelo publicado:** importaciones netas mensuales de teléfonos móviles de México (importaciones −
> exportaciones, unidades), 2015-01 a 2026-08, de **UN Comtrade** (`MX_NATIONAL_TRADE`, ver
> `data/raw/mx_national/README.md`). Es un indicador de oferta (*sell-in*), no venta al consumidor, y no tiene
> desglose por marca ni modelo porque esos datos no son públicos. La demo sintética de una tienda se usa solo en
> las pruebas; la arquitectura sigue lista para el POS real de un comercio (`POS_REAL`).

## Qué hace
- **ETL** con validación y trazabilidad (`lineage.json`, `quality_report.json`): serie nacional
  (`ml/etl/mx_national.py`, sin rellenar huecos) y POS de comercio (`ml/etl/pipeline.py`).
- **Pronóstico** a 1–3 meses con intervalo del 80 %, comparando baselines, Random Forest, HistGradientBoosting y
  XGBoost mediante backtest de origen rodante.
- **API REST** (FastAPI): `/health`, `/brands`, `/models`, `/sales`, `/predictions` (POST/GET), `/metrics`,
  `/model-info`, `/market-context`, `/inventory/plan`. Documentación en `/docs`.
- **Dashboard** (Streamlit + Plotly, en español). Con `DATA_SOURCE=mx`: resumen nacional, histórico nacional,
  pronóstico, evaluación, contexto de mercado (IDC) y limitaciones. Con `demo`/`pos`: además marcas, modelos e
  inventario.
- **MLOps**: MLflow, versionado de modelos y datos, monitoreo de deriva (PSI).
- **AWS** (desplegado): EC2 Ubuntu + systemd + PostgreSQL local, S3 por capas; dashboard público en
  https://3-80-56-149.nip.io (cambia al reiniciar el laboratorio; nginx + Let's Encrypt, límite de peticiones), API y BD sin exponer. Ver `infrastructure/aws/deployment_plan.md`.

## Estructura
```text
backend/app/        API: core (config, seguridad, logs), database, models (ORM), schemas, services, api
backend/alembic/    Migraciones
frontend/           Dashboard: streamlit_app.py (menú según origen), views/national/, views/, components/
ml/                 etl/, features/, training/, evaluation/, inference/, monitoring/
data/               raw/mx_national/ (serie nacional real), raw/pos/ (fuera de Git), sample_synthetic/, market_context/, processed/, curated/
models/             Artefactos por origen (fuera de Git; se regeneran)
infrastructure/     aws/ (S3, plan de despliegue), deployment/ (setup Ubuntu, systemd)
scripts/            Comandos del flujo completo
reports/            Fuentes, arquitectura, diccionario, model card, resultados, rúbrica, informe, guion
tests/              72 pruebas pytest
```

## Instalación (Windows, Python 3.10+)
```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt   # versiones exactas probadas: requirements.lock.txt
copy .env.example .env            # y define API_KEY con: python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Ejecución del flujo completo (mercado nacional, datos reales)
```bash
python scripts/download_mx_trade.py --start 2015-01 --end 2026-09  # 1. UN Comtrade (público, ~30 min la 1.ª vez)
python scripts/run_etl.py --source mx          # 2. ETL → data/processed/mx, data/curated/mx
python scripts/train_model.py --source mx      # 3. entrenamiento + evaluación + MLflow → models/mx
python scripts/load_database.py --source mx    # 4. migraciones + carga en la BD (SQLite por defecto)
uvicorn backend.app.main:app --port 8000       # 5. API (DATA_SOURCE=mx en .env) → http://localhost:8000/docs
streamlit run frontend/streamlit_app.py        # 6. Dashboard → http://localhost:8501
```
Demo de tienda: `python scripts/generate_synthetic_data.py` y `--source demo` en los pasos 2–4.
Extras:
```bash
python scripts/check_drift.py --source mx      # deriva de datos
mlflow ui --backend-store-uri sqlite:///mlflow.db
python scripts/sync_s3.py --source mx          # plan de carga a S3 (dry-run)
python scripts/provision_aws.py plan           # plan de despliegue (sin cambios)
```

## Usar datos POS reales
Ver `data/raw/pos/README.md`: autorización, anonimización, ≥ 31 meses, mapeo de columnas; luego
`--source pos` en los scripts y `DATA_SOURCE=pos` en `.env`.

## Pruebas y calidad
```bash
pytest                                   # 72 pruebas
pytest --cov=ml --cov=backend --cov=infrastructure
ruff check .
```

## Resultados (serie nacional real)
Ver `reports/model_results_mx.md`. Random Forest seleccionado por backtest (2025-03 a 2026-02: WAPE 0.111 vs 0.192
del mejor baseline). En la prueba final (2026-03 a 2026-08) **no superó al baseline**: WAPE 0.141 vs 0.079 de la media
móvil de 3 meses, con sobrepronóstico en 15 de 18 casos ante la caída del mercado de 2026; cobertura real del
intervalo 80 %: 78 %. Corregir la adaptación a cambios de nivel es el siguiente paso.

## Seguridad
- Sin credenciales en el código; AWS por perfil de CLI o rol de instancia.
- `.env`, llaves, datos POS y bases locales excluidos de Git.
- `POST /predictions` y `/inventory/plan` requieren `X-API-Key`; en producción la API escucha solo en localhost.
- Logs con enmascaramiento de secretos; configuración de producción validada (rechaza SQLite y claves débiles).

## Documentación
| Documento | Contenido |
|---|---|
| `reports/informe_academico.md` | Informe completo (21 secciones) |
| `reports/data_sources.md` | Investigación de fuentes de datos |
| `reports/architecture.md` | Diagramas de arquitectura, flujo y modelo de datos |
| `reports/data_dictionary.md` | Diccionario de datos y variables |
| `reports/model_card.md` | Ficha del modelo |
| `reports/model_results_mx.md` | Resultados del modelo nacional (generados por el entrenamiento) |
| `data/raw/mx_national/README.md` | Origen, alcance y calidad de la serie nacional |
| `reports/rubric_traceability.md` | Matriz de la rúbrica UTBIS |
| `reports/postgresql_installation_options.md` | Alternativas de instalación de PostgreSQL |
| `infrastructure/aws/deployment_plan.md` | Plan, permisos y costos de AWS |
| `reports/demo_script.md` | Guion de demostración |
