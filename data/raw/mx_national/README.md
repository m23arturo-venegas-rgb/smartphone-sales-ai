# Serie nacional de México — teléfonos móviles (datos REALES)

| Campo | Valor |
| --- | --- |
| Origen (`data_origin`) | `MX_NATIONAL_TRADE` (`--source mx`), `is_real_data = true` |
| Fuente | UN Comtrade (https://comtradeplus.un.org), acceso público de consulta (sin credenciales); reportante México (484), socio: Mundo |
| Productos | 8517.12 teléfonos para redes celulares o inalámbricas (hasta 2022-11, incluye smartphones); 8517.13 smartphones y 8517.14 otros celulares (desde 2022-12) |
| Flujos | Importaciones (M) y exportaciones (X), valor en USD y cantidad en unidades |
| Cobertura descargada | 2015-01 a 2026-08 (140 meses, sin huecos). 2026-09 aún no estaba publicado al descargar (2026-12-07) |
| Archivo | `comtrade_mx_mobile_phones_monthly.csv` (+ `.metadata.json`); `comtrade_raw/` es caché local y no se versiona |
| Descarga | `python scripts/download_mx_trade.py --start 2015-01 --end <AAAA-MM>` |

## Qué mide y qué no

- **Variable que se pronostica:** importaciones − exportaciones de teléfonos móviles por mes (unidades): los teléfonos
  que **entran al mercado mexicano**. Es un indicador de **oferta (sell-in)**, no venta al consumidor; el inventario
  en tránsito o en almacén separa ambos números.
- **Sin desglose por marca ni por modelo**: no existen datos públicos reales de ventas nacionales con ese detalle
  (los venden firmas como Counterpoint o GfK).
- **Validación con fuentes independientes:** el primer trimestre de 2025 suma 6.59 millones de unidades netas; IDC
  reportó 7 millones de envíos a México en ese trimestre.

## Calidad

- Dos registros traen la cantidad solo en el campo alterno de Comtrade (`altQty`, misma unidad) y se usa ese valor:
  exportaciones de 2016-10 (646 307 u.) y exportaciones 8517.14 de 2026-07 (25 868 u., con un valor declarado de
  solo US$1 479, probable error de la fuente; pesa ≈1.5 % de ese mes). Ambos quedan listados en
  `data/processed/mx/quality_report.json` (`qty_from_alt_field`).
- El ETL (`ml/etl/mx_national.py`) se detiene si falta un mes, si una cantidad no está en unidades o si un mes
  tiene más exportaciones que importaciones: no inventa ni rellena valores.
