"""Genera reports/model_results_<origen>.md a partir de los artefactos REALES de la ejecución."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ml.config import DISCLAIMER_SYNTHETIC, REPORTS_DIR, DataSource


def _fmt(v, nd=3):
    return "—" if v is None or (isinstance(v, float) and pd.isna(v)) else f"{v:.{nd}f}"


def write_results_report(res: dict, source: DataSource, out_dir: Path = REPORTS_DIR) -> Path:
    md, mt = res["metadata"], res["metrics"]
    comp: pd.DataFrame = res["comparison"]
    best_per_algo = comp.sort_values("wape").groupby("algorithm", as_index=False).first().sort_values("wape")
    lines = [
        f"# Resultados del modelo — origen `{source.data_origin}`",
        "",
        "> Archivo generado automáticamente por `scripts/train_model.py` con los artefactos de la ejecución.",
        "",
    ]
    if not source.is_real_data:
        lines += [f"> **{DISCLAIMER_SYNTHETIC}**", ""]
    lines += [
        "## Ejecución",
        "",
        f"- Versión: `{md['version']}`",
        f"- Fecha de entrenamiento (UTC): {md['trained_at']}",
        f"- Versión de datos (SHA-256 de archivos fuente): `{md['data_version']}`",
        f"- Histórico: {md['history']['start']} a {md['history']['end']} · {md['history']['n_series']} series · "
        f"{md['history']['n_training_rows']} filas (origen × horizonte)",
        f"- Estrategia: {md['strategy']}; horizonte máximo {md['max_horizon']} meses",
        f"- Pliegues de backtest (mes objetivo): {md['split']['backtest_folds']}",
        f"- Inicio de prueba: {md['split']['test_start']}",
        f"- MLflow: {'run ' + md['mlflow'].get('run_id', '') if md['mlflow'].get('enabled') else 'no registrado'}",
        "",
        "## Comparación de candidatos (backtest de origen rodante, mejor configuración por algoritmo)",
        "",
        "| Algoritmo | Baseline | WAPE | MAE | RMSE | sMAPE | σ WAPE entre pliegues | Parámetros |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for _, r in best_per_algo.iterrows():
        lines.append(f"| {r['algorithm']} | {'sí' if r['is_baseline'] else 'no'} | {_fmt(r['wape'])} | "
                     f"{_fmt(r['mae'])} | {_fmt(r['rmse'])} | {_fmt(r['smape'])} | {_fmt(r['wape_fold_std'])} | "
                     f"`{r['params']}` |")
    t, b = mt["test"], mt["test_best_baseline"]
    lines += [
        "",
        f"**Modelo seleccionado:** `{md['algorithm']}` con `{md['params']}` (menor WAPE medio en backtest).",
        "",
        "## Evaluación final en prueba (una sola vez, sin usarse para decisiones)",
        "",
        "| Métrica | Modelo seleccionado | Mejor baseline (" + b["algorithm"] + ") |",
        "|---|---:|---:|",
    ]
    for k, label in [("mae", "MAE (unidades)"), ("rmse", "RMSE (unidades)"), ("wape", "WAPE"),
                     ("smape", "sMAPE"), ("mape_nonzero", "MAPE (solo y≠0)"), ("r2", "R²")]:
        lines.append(f"| {label} | {_fmt(t[k])} | {_fmt(b[k])} |")
    lines += [
        f"| Observaciones con y=0 excluidas del MAPE | {int(t['mape_zeros_excluded'])} | "
        f"{int(b['mape_zeros_excluded'])} |",
        f"| Cobertura del intervalo 80 % | {_fmt(t['interval_coverage_80'])} | — |",
        f"| n | {int(t['n'])} | {int(b['n'])} |",
        "",
        f"Mejora de WAPE frente al mejor baseline: **{_fmt(mt['improvement_vs_baseline_wape_pct'], 1)} %**.",
        "",
        "### Por horizonte",
        "",
        "| Horizonte | MAE | WAPE | n |",
        "|---:|---:|---:|---:|",
    ]
    for r in mt["test_by_horizon"]:
        lines.append(f"| {int(r['horizon'])} | {_fmt(r['mae'])} | {_fmt(r['wape'])} | {int(r['n'])} |")
    lines += ["", "### Por marca", "", "| Marca | MAE | WAPE | n |", "|---|---:|---:|---:|"]
    for r in mt["test_by_brand"]:
        lines.append(f"| {r['brand']} | {_fmt(r['mae'])} | {_fmt(r['wape'])} | {int(r['n'])} |")
    rs = mt["residuals_test"]
    lines += [
        "",
        "## Análisis de residuos (prueba; residuo = real − pronóstico)",
        "",
        f"- Sesgo medio: {_fmt(rs['mean_error_bias'])} unidades; mediana: {_fmt(rs['median_error'])}",
        f"- Desviación estándar: {_fmt(rs['std_error'])}",
        f"- Proporción de sobrepronóstico: {_fmt(rs['share_overforecast'])}",
        f"- Autocorrelación lag-1 media por serie: {_fmt(rs['lag1_autocorr_by_series_mean'])}",
        "",
    ]
    if mt["permutation_importance_test_mae"]:
        lines += ["## Importancia por permutación (aumento de MAE en prueba)", "",
                  "| Variable | Importancia |", "|---|---:|"]
        lines += [f"| {k} | {_fmt(v, 4)} |" for k, v in list(mt["permutation_importance_test_mae"].items())[:10]]
        lines.append("")
    lines += [
        "## Interpretación y límites",
        "",
        "- El modelo de producción se reentrena con todo el histórico usando el algoritmo y los hiperparámetros "
        "seleccionados; las métricas de prueba corresponden a su gemelo entrenado sin el periodo de prueba.",
        "- Los intervalos del 80 % son empíricos (residuos del backtest); su cobertura real en prueba se "
        "informa arriba.",
    ]
    if not source.is_real_data:
        lines.append("- Al ser datos sintéticos generados con reglas conocidas, estas métricas solo verifican "
                     "que el pipeline funciona; **no** estiman el desempeño con ventas reales.")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"model_results_{source.key}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
