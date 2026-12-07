# Datos POS reales (`POS_REAL`) — carpeta fuera de Git

Aquí se colocan las exportaciones del punto de venta de un comercio de Puebla que **autorizó por escrito** su uso.
Todo el contenido de esta carpeta (excepto este README y el ejemplo de mapeo) está excluido de Git.

## Requisitos antes de cargar datos
1. Autorización escrita del comercio (alcance, uso académico, conservación, publicación de resultados agregados).
2. Anonimización: eliminar nombres, teléfonos, correos o RFC de clientes y de empleados. El sistema solo necesita
   fecha, marca, modelo y unidades (opcional: precio, importe, descuento, sucursal, canal, gama, promoción).
3. Mínimo recomendado: **24 meses** de historial (el entrenamiento exige ≥ 30 meses objetivo; con menos, el
   script se detiene con un mensaje explícito).

## Formato aceptado
CSV o Excel. Los encabezados se reconocen automáticamente en español o inglés (`Fecha`, `Marca`, `Modelo`,
`Cantidad`, `Precio_Unitario`, `Importe`, `Sucursal`…). Si los nombres son distintos, copia
`column_mapping.example.json` como `column_mapping.json` y ajústalo:

```json
{"Fecha de ticket": "sale_date", "Fabricante": "brand", "Equipo": "model", "Pzas": "units"}
```

## Ejecución
```bash
python scripts/run_etl.py --source pos
python scripts/train_model.py --source pos
python scripts/load_database.py --source pos
# y en .env: DATA_SOURCE=pos
```
Los artefactos quedan en `data/processed/pos/`, `data/curated/pos/` y `models/pos/`, separados de la demo.
Si un archivo declara `Origen_Dato=SYNTHETIC_DEMO`, el ETL lo rechaza para no mezclar orígenes.
