# Contexto de mercado (`MARKET_SHIPMENTS`) — datos REALES de IDC

**Envíos de fabricantes (shipments) a nivel mundial, no ventas al consumidor.** Se muestran en el dashboard solo como
contexto y **no** se usan para entrenar el modelo ni se mezclan con las series de venta.

## Archivo cargado: `idc_worldwide_smartphone_shipments.csv`
Transcripción literal de las tablas *"Top 5 Companies, Worldwide Smartphone Shipments, Market Share, and
Year-Over-Year Growth"* (millones de unidades) de los comunicados públicos de IDC. Consultados el 2026-12-07.

| Trimestre | Comunicado de IDC (columna usada) | Estado |
|---|---|---|
| 2024-Q4 | Q4 2025, 13-ene-2026 (columna 4Q24) — `/resource-center/press-releases/q425mobilephonetop5/` | Preliminar |
| 2025-Q1 | Q1 2026, 14-abr-2026 (columna 1Q25) — `/resource-center/press-releases/1q26-mpt-top5` | Preliminar |
| 2025-Q2 | Q2 2026, 28-ago-2026 (columna 2Q25) — `/promo/smartphone-market-share/market-share/` | Final |
| 2025-Q3 | Q3 2026, 26-nov-2026 (columna 3Q25) — `/promo/smartphone-market-share/` | Final |
| 2025-Q4 | Q4 2025, 13-ene-2026 (columna 4Q25) | Preliminar |
| 2026-Q1 | Q1 2026, 14-abr-2026 (columna 1Q26) | Preliminar |
| 2026-Q2 | Q2 2026, 28-ago-2026 (columna 2Q26) | Final |
| 2026-Q3 | Q3 2026, 26-nov-2026 (columna 3Q26) | Final |

Reglas aplicadas:
- Se usa la cifra más reciente publicada para cada trimestre (las finales reemplazan a las preliminares).
- "Otros" = fila *Others* de IDC (marcas fuera del top 5: Motorola, Huawei, Google, Transsion, etc.).
- La suma de las 6 filas difiere del *Total* publicado en ≤ 0.2 millones por el redondeo de IDC.
- Se excluye 2024-Q3: en ese trimestre IDC lista a Transsion en lugar de OPPO, y la serie quedaría discontinua.
- Las páginas `/promo/...` de IDC se actualizan con cada trimestre; las cifras quedan registradas aquí.
- Sin desglose por marca para México: los comunicados públicos de Omdia/Canalys solo dan totales del país
  (p. ej. 7.4 M de unidades en 3Q25), por lo que no se incluyen.

## Agregar otra fuente
Coloca un CSV con columnas `source, source_url, region, period (YYYY-Qn), brand, shipments_millions` y ejecuta
`python scripts/load_database.py --source demo`.
