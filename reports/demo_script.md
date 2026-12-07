# Guion de demostración (≈ 12 minutos)

**Preparación (antes de la sesión)**
```bash
.venv\Scripts\activate
uvicorn backend.app.main:app --port 8000        # terminal 1
streamlit run frontend/streamlit_app.py          # terminal 2
```

| Min | Paso | Qué mostrar | Mensaje clave |
|---|---|---|---|
| 0–1 | Problema | Diapositiva: pequeños comercios de Puebla compran por intuición | Hipótesis del proyecto (no impacto medido) |
| 1–2 | Datos | `reports/data_sources.md`: no existe dataset público de ventas reales por modelo | Por eso se usa demo sintética **etiquetada** y el sistema está listo para POS reales |
| 2–3 | ETL | `python scripts/run_etl.py --source demo`: duplicados, devoluciones, atípicos detectados; `lineage.json` | Trazabilidad de cada transformación |
| 3–5 | Dashboard: Resumen, Histórico, Comparación | Filtros por fecha, marca y modelo; banner amarillo de datos sintéticos | La interfaz nunca oculta el origen de los datos |
| 5–7 | Evaluación | Comparación contra baselines, error por horizonte, cobertura del intervalo (68 %) | Se informa también lo que no salió bien |
| 7–9 | Pronóstico | Generar pronóstico de un modelo vigente; intentar uno descontinuado (iPhone 13) → mensaje 409 | Validación y honestidad del sistema |
| 9–10 | API | `http://localhost:8000/docs`: `POST /predictions` sin clave → 401 | Seguridad mínima |
| 10–11 | MLOps | `mlflow ui --backend-store-uri sqlite:///mlflow.db`; `python scripts/check_drift.py` | Experimentos y deriva |
| 11–12 | Despliegue y cierre | `infrastructure/aws/deployment_plan.md` / instancia EC2 si fue aprobada | Siguiente paso: datos POS reales de un comercio |

**Preguntas probables**
- ¿Por qué no usar Kaggle? → Los datasets con el esquema completo son sintéticos declarados o de procedencia no documentada.
- ¿Por qué XGBoost? → Menor WAPE en backtest; en prueba apenas supera al baseline (1.6 %), lo que se reporta.
- ¿Qué pasa con modelos nuevos? → Fuera de alcance: no hay historial para pronosticarlos.
