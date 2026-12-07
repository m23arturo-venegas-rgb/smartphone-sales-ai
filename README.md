# SmartphoneSales AI

Sistema inteligente de análisis y predicción de ventas de smartphones (Apple, Samsung, Xiaomi, Motorola, OPPO,
vivo, Huawei, Google) para pequeños comercios y distribuidores de Puebla.
Proyecto final — Ingeniería en Desarrollo y Gestión de Software, UTBIS Puebla.

> ⚠️ **Datos actuales: SINTÉTICOS de demostración (`SYNTHETIC_DEMO`).** No existe un dataset público verificable
> de ventas reales por modelo (ver `reports/data_sources.md`). El sistema está listo para importar el POS real de
> un comercio (`POS_REAL`) sin cambiar código. Ninguna métrica actual representa desempeño con ventas reales.

## Qué hace
- **ETL** con validación, limpieza, agregación mensual y trazabilidad (`lineage.json`, filas rechazadas con motivo).
- **Pronóstico** de unidades por marca/modelo a 1–3 meses con intervalo del 80 %, comparando baselines,
  Random Forest, HistGradientBoosting y XGBoost mediante backtest de origen rodante.
- **API REST** (FastAPI): `/health`, `/brands`, `/models`, `/sales`, `/predictions` (POST/GET), `/metrics`,
  `/model-info`, `/market-context`, `/inventory/plan`. Documentación en `/docs`.
- **Dashboard** (Streamlit + Plotly, en español): resumen, histórico, comparación de marcas, análisis por modelo,
  pronóstico, evaluación, contexto de mercado, apoyo a inventario y limitaciones.
- **MLOps**: MLflow, versionado de modelos y datos, monitoreo de deriva (PSI).
- **AWS** (desplegado): EC2 Ubuntu + systemd + PostgreSQL local, S3 por capas; dashboard público en
  https://98-93-214-173.nip.io (nginx + Let's Encrypt, límite de peticiones), API y BD sin exponer. Ver `infrastructure/aws/deployment_plan.md`.

## Estructura
```text
backend/app/        API: core (config, seguridad, logs), database, models (ORM), schemas, services, api
backend/alembic/    Migraciones
frontend/           Dashboard: streamlit_app.py (navegación), views/ (páginas), components/
ml/                 etl/, features/, training/, evaluation/, inference/, monitoring/
data/               sample_synthetic/ (demo), raw/pos/ (POS real, fuera de Git), market_context/, processed/, curated/
models/             Artefactos por origen (fuera de Git; se regeneran)
infrastructure/     aws/ (S3, plan de despliegue), deployment/ (setup Ubuntu, systemd)
scripts/            Comandos del flujo completo
reports/            Fuentes, arquitectura, diccionario, model card, resultados, rúbrica, informe, guion
tests/              60 pruebas pytest
```

## Instalación (Windows, Python 3.10+)
```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt   # versiones exactas probadas: requirements.lock.txt
copy .env.example .env            # y define API_KEY con: python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Ejecución del flujo completo
```bash
python scripts/generate_synthetic_data.py      # 1. datos SINTÉTICOS (o coloca tu POS en data/raw/pos/)
python scripts/run_etl.py --source demo        # 2. ETL → data/processed/demo, data/curated/demo
python scripts/train_model.py --source demo    # 3. entrenamiento + evaluación + MLflow → models/demo
python scripts/load_database.py --source demo  # 4. migraciones + carga en la BD (SQLite por defecto)
uvicorn backend.app.main:app --port 8000       # 5. API → http://localhost:8000/docs
streamlit run frontend/streamlit_app.py        # 6. Dashboard → http://localhost:8501
```
Extras:
```bash
python scripts/check_drift.py --source demo    # deriva de datos
mlflow ui --backend-store-uri sqlite:///mlflow.db
python scripts/sync_s3.py --source demo        # plan de carga a S3 (dry-run)
python scripts/provision_aws.py plan           # plan de despliegue (sin cambios)
```

## Usar datos POS reales
Ver `data/raw/pos/README.md`: autorización, anonimización, ≥ 24 meses, mapeo de columnas; luego
`--source pos` en los scripts y `DATA_SOURCE=pos` en `.env`.

## Pruebas y calidad
```bash
pytest                                   # 60 pruebas
pytest --cov=ml --cov=backend --cov=infrastructure
ruff check .
```

## Resultados (datos sintéticos)
Ver `reports/model_results_demo.md`. Resumen: XGBoost seleccionado (WAPE backtest 0.230 vs 0.295 del mejor
baseline); en prueba WAPE 0.323 vs 0.329 (mejora del 1.6 %); cobertura real del intervalo 80 %: 68 %.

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
| `reports/model_results_demo.md` | Resultados generados por el entrenamiento |
| `reports/rubric_traceability.md` | Matriz de la rúbrica UTBIS |
| `reports/postgresql_installation_options.md` | Alternativas de instalación de PostgreSQL |
| `infrastructure/aws/deployment_plan.md` | Plan, permisos y costos de AWS |
| `reports/demo_script.md` | Guion de demostración |
| `PROMPT_MAESTRO_SmartphoneSales_AI.md` | Documento de requisitos original |
