# Fuentes de datos históricos — SmartphoneSales AI

> **Fase 1 — Diagnóstico y fuentes.** Fecha de consulta de todas las fuentes: **2026-12-06**.
> Método: búsqueda en la API pública de metadatos de Kaggle (`/api/v1/datasets/list` y `/api/v1/datasets/view`, sin credenciales) con las consultas `smartphone sales`, `mobile phone sales`, `retail sales smartphone`, `mobile sales monthly`, `phone sales brand model`, `smartphone shipments` y `mobile phone store sales` (2 páginas cada una), más búsquedas web para IDC, Counterpoint, Omdia e INEGI.
> **No se descargó ningún archivo.** Las columnas y la procedencia se toman de la ficha publicada por el autor; deben confirmarse al descargar.

## 1. Tipos de dato (glosario obligatorio)

| Tipo | Significado | ¿Sirve para pronosticar ventas al consumidor? |
|---|---|---|
| *Sell-through* | Venta real al consumidor final (POS) | Sí — objetivo ideal |
| Venta del comercio/distribuidor | Ventas registradas por un comercio o distribuidor | Sí, para esa población |
| *Sell-in* | Envíos del distribuidor al comercio | No directamente |
| *Shipments* | Envíos del fabricante al canal | No; solo pronóstico de envíos |
| Interés de búsqueda | Google Trends (índice 0–100) | No; solo variable auxiliar |
| Sintético | Generado artificialmente | No; solo pruebas de software |

## 2. Esquema mínimo requerido

Fecha o periodo · marca · modelo · unidades vendidas (§3.3 del documento maestro).

## 3. Tabla de fuentes evaluadas

### 3.A Registros de venta (transaccionales)

| # | Fuente / propietario | URL exacta | Tipo de dato (según ficha) | Periodo | Granularidad | Variables | Formato | Licencia | Limitaciones | Decisión |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | Comercio/distribuidor de Puebla (por gestionar) | — | *Sell-through* real (POS) | Por confirmar | Diaria/transacción | Fecha, marca, modelo, unidades (+ precio, sucursal, inventario si existen) | CSV/Excel | Autorización escrita del comercio; anonimización | **No disponible aún** | **Apta (fuente preferida)** si se obtiene |
| A2 | Kaggle — Sheela Kasbekar, *Mobile Sales Data* | https://www.kaggle.com/datasets/sheelakasbekar/mobile-sales-data | Transacciones de smartphones en ciudades de India; **procedencia no declarada** | No indicado en ficha | Transacción (día/mes/año) | Transaction ID, Day, Month, Year, Brand, Units Sold, Price Per Unit, Customer Name, Customer Age, City, Payment Method, Ratings, Mobile Model | XLSX (297 666 B) | CC0 | No dice si es real o simulado; incluye nombre de cliente; el mismo archivo (idéntico tamaño) está republicado por otros autores (A3, A4) | **Complementaria — solo demostración**, no como resultado real |
| A3 | Kaggle — Sakshi Dekate, *Mobile Sales Data* | https://www.kaggle.com/datasets/sakshidekate/mobile-sales-data | Mismo archivo que A2 + dashboard Power BI | Ficha: 4 K transacciones, 19 K unidades | Transacción | Igual que A2 | XLSX + PBIX | CC0 | Republicación; sin procedencia | No apta (duplicado de A2) |
| A4 | Kaggle — Lakindu Chalamina, *Mobile Sales Data India* | https://www.kaggle.com/datasets/lakinduchalamina/mobile-sales-data-india | Mismo contenido en 3 hojas (3 835 filas) | Ficha: "October 2021 to 2024", pero "Month: All values = 10" | Diaria | Igual que A2, normalizado | XLSX | Unknown | Ficha contradictoria; licencia desconocida | No apta |
| A5 | Kaggle — Vinoth Kanna, *Mobiles & laptop Sales Data* | https://www.kaggle.com/datasets/vinothkannaece/mobiles-and-laptop-sales-data | **"randomly generated data"** (sintético) | — | Transacción | 16 columnas: producto, marca, cliente, venta | CSV (9.1 MB) | Apache 2.0 | Sintético declarado | No apta (solo pruebas) |
| A6 | Kaggle — Abhishek Awasthi, *Mobile_Sales_Data* | https://www.kaggle.com/datasets/abhishekawasthi151/mobile-sales-data | **"randomly generated data"** | — | Transacción | 16 columnas | CSV (4.5 MB) | CC0 | Sintético declarado | No apta |
| A7 | Kaggle — mhmdsallah, *Mobile phones Retail Store* | https://www.kaggle.com/datasets/mhmdsallah/mobile-phones-retail-store | **Sintético (Faker)** | — | Transacción | Transaction_ID, Brand, Model, Price, … | CSV (9.5 MB) | Other | Sintético declarado | No apta |
| A8 | Kaggle — Mohamed Moharam, *Global iPhone Sales 700K* | https://www.kaggle.com/datasets/mohamedmoharam88/global-iphone-sales-smartphone-2m-units | **Sintético declarado** | 2017–2025 | Trimestral | year, quarter, model_name, units_sold, … | CSV (62 MB) | Unknown | Sintético; solo Apple | No apta |
| A9 | Kaggle — Abdulsamet, *Mobile Sales Dataset with Dashboard* | https://www.kaggle.com/datasets/abdulsametzci/mobile-sales-dataset-with-interactive-dashboard | **Sintético declarado** | — | Transacción | marca, modelo, ingresos | XLSX | CC BY-SA 4.0 | Sintético | No apta |
| A10 | Kaggle — Jawad Ahmed, *iPhone Sales Analytics* | https://www.kaggle.com/datasets/jawadaahmed/iphone-sales-analytics-dataset | "simulates real-world retail" | — | Transacción | modelo, cantidad, precio | CSV (7 KB) | CC0 | Simulado; solo Apple; muy pequeño | No apta |
| A11 | Kaggle — Shubham Sharma, *Smartphone Retail Outlet Sales* | https://www.kaggle.com/datasets/shubham2703/smartphone-retail-outlet-sales-data | **"fictional and created for educational purposes"** | 1 año fiscal | Diaria | Date, Quantity, Price, tipo de producto (sobre todo accesorios) | CSV | CC BY 4.0 | Ficticio; sin marca/modelo | No apta |
| A12 | Kaggle — Kamakshi Kumari, *Mobile Sales Performance* | https://www.kaggle.com/datasets/kamakshikumari/mobile-sales-performance | Transacciones en India (procedencia no declarada) | — | Transacción | marcas, ciudad, ratings | XLSX | Unknown | Licencia desconocida | No apta |
| A13 | Kaggle — DataZng, *Wireless Corp Retail Business Data* | https://www.kaggle.com/datasets/datazng/wireless-company-retail-dataset-t-mobileultraetc | Declara datos reales de un cliente de consultoría (EE. UU.) | 4 meses | Transacción | artículo, categoría, proveedor, KPI | XLSX + imágenes | CC0 | 4 meses es insuficiente para pronóstico; incluye servicios, no solo equipos | No apta para entrenar |
| A14 | Kaggle — Cameron Seamons, *Electronic Sales Sep2023–Sep2024* | https://www.kaggle.com/datasets/cameronseamons/electronic-sales-sep2023-sep2024 | Transacciones de una empresa de electrónica (procedencia no declarada) | 2023-09 a 2024-09 | Transacción | Product Type (Smartphone…), SKU, Total Price | CSV | MIT | Sin marca ni modelo de smartphone | No apta |
| A15 | Kaggle — kk, *Marketplace Electronic (Phone) Data Sales* | https://www.kaggle.com/datasets/kurniakh/marketplace-data | Rastreo (crawling) diario de un marketplace | 2020-01 a 2020-05 | Diaria | estadísticas de comercio/producto | CSV (3.7 MB) | "© Original Authors" | 5 meses; derechos del marketplace; método de rastreo no documentado | No apta |

### 3.B Datos de producto/precio (sin fecha ni unidades)

| # | Fuente | URL | Tipo | Decisión |
|---|---|---|---|---|
| B1 | Kaggle — Yamin Hossain, *Smartphones Sales Dataset* | https://www.kaggle.com/datasets/yaminh/smartphone-sale-dataset | Precios de venta/descuentos (India) | No apta: sin fecha ni unidades |
| B2 | Kaggle — Fatih Yavuz, *Smartphone_sales* | https://www.kaggle.com/datasets/fatihyavuzz/smartphone-sales | Especificaciones y precio final | No apta: sin fecha ni unidades |
| B3 | Kaggle — Muhammad Roshaan Riaz, *World's Best-Selling Phones* | https://www.kaggle.com/datasets/muhammadroshaanriaz/global-best-selling-phone-sales | Top 120 modelos, año de lanzamiento, unidades acumuladas (millones) | No apta para series; complementaria para contexto |

### 3.C Estadísticas de mercado (envíos de fabricantes)

| # | Fuente / propietario | URL | Tipo | Periodo | Granularidad | Licencia | Limitaciones | Decisión |
|---|---|---|---|---|---|---|---|---|
| C1 | Kaggle — Stevie Adrianus (datos atribuidos a Counterpoint) | https://www.kaggle.com/datasets/stevieadrianus/global-smartphone-shipments-in-mn | *Shipments* globales por marca | Q1 2019 – Q4 2021 | Trimestral | CC0 (dado por el republicador; los datos son de Counterpoint) | 12 trimestres; global, no México; derechos de redistribución dudosos | Complementaria (contexto) |
| C2 | Kaggle — Andrew Graham (atribuido a Counterpoint) | https://www.kaggle.com/datasets/andrewtgraham/global-phone-sales-by-company-samsung-apple-huawei | *Shipments* globales por marca | Ver archivo | Trimestral | Other: atribuir a Counterpoint | Global; corto | Complementaria |
| C3 | Kaggle — Sachin B., *Global Smartphone Market Share 2021 Q2–2024 Q1* | https://www.kaggle.com/datasets/sachinb34/global-smartphone-market-share-2021-q2-2024-q1 | *Shipments* y participación | 2021 Q2 – 2024 Q1 | Trimestral | Other | Fuente original no indicada en la ficha | Complementaria |
| C4 | Kaggle — liliya2005 (agregado de IDC) | https://www.kaggle.com/datasets/liliya2005/smartphone-sales-worldwide-2018-2023 | Llamado "sales", pero las cifras de IDC son **envíos** | 2018–2023 | Anual | CC0 (republicador) | 6 puntos anuales; la ficha confunde envíos con ventas | Complementaria (contexto) |
| C5 | Counterpoint Research — Market Monitor México | https://counterpointresearch.com/cn/reports/market-monitor-oem-shipment-by-region-and-countries-q1-2025-mexico | *Shipments* México por OEM | Trimestral (p. ej. Q1 2025) | Trimestral | Informe de pago | Requiere compra/suscripción; no se verificó la descarga | Complementaria (solo cifras citadas en notas públicas) |
| C6 | Counterpoint — nota pública "Mexico Smartphone Shipments Plunge 21% YoY in Q4 2022" | https://www.counterpointresearch.com/insights/mexico-smartphone-shipments-plunge-21-yoy-q4-2022/ | Participación de envíos en México (Samsung 27.1 %, Motorola 22.6 % en Q4 2022, según resumen de búsqueda) | Q4 2022 | Trimestral | Derechos reservados (citar) | Nota puntual, no serie | Complementaria (justificación de marcas) |
| C7 | Counterpoint Model Tracker | https://counterpointresearch.com/default.htm/coverage/smartphones/smartphone-model-tracker | Ventas mensuales por modelo (dato comercial) | Mensual | Mensual | **De pago** | Inaccesible sin licencia | No disponible |
| C8 | IDC — Smartphone Market Share | https://www.idc.com/promo/smartphone-market-share/market-share/ | *Shipments* globales (participación) | Trimestral | Trimestral | Derechos reservados; datos detallados de pago | Acceso a la página no verificado en esta sesión | Complementaria |
| C9 | Telecomlead (cita a Omdia) — México Q2 2026 | https://telecomlead.com/smart-phone/mexico-smartphone-market-q2-2026-samsung-leads-with-30-share-as-rising-memory-costs-hit-phone-demand-127557 | Participación de envíos México 2Q26 (Samsung 30 %, Xiaomi 17 %, Apple 14 %, Motorola 11 %, OPPO 11 %, según resumen de búsqueda) | 2Q 2026 | Trimestral | Prensa; dato de Omdia | Fuente secundaria; verificar contra Omdia | Complementaria (contexto del mercado mexicano) |

### 3.D Contexto territorial y auxiliares

| # | Fuente | URL | Tipo | Uso |
|---|---|---|---|---|
| D1 | INEGI — DENUE (SCIAN 4662: comercio al por menor de equipo de cómputo, teléfonos y comunicación) | https://www.inegi.org.mx/app/mapa/denue/ | Número de unidades económicas | Justificación territorial (Puebla). Cifra de Puebla pendiente de consulta con filtro estado 21 + SCIAN 4662 |
| D2 | DataMéxico — perfil de la rama 4662 | https://www.economia.gob.mx/datamexico/es/profile/industry/retail-trade-of-furniture-computer-equipment-and-accessories-telephones-and-other-communication-devices | Unidades económicas, empleo | Justificación territorial |
| D3 | INEGI — Censos Económicos 2024, resultados definitivos Puebla | https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/ce/CE_2024_Def_Pue.pdf | Estadística económica estatal | Justificación territorial |
| D4 | Google Trends | https://trends.google.com/trends/ | Interés de búsqueda relativo (0–100) | Solo variable auxiliar/EDA; **nunca como unidades vendidas**. No hay API oficial gratuita; la librería no oficial `pytrends` puede fallar por límites de uso |

## 4. Conclusiones de la Fase 1

1. **No se encontró ningún dataset público verificable de ventas reales al consumidor (*sell-through*) de smartphones con fecha + marca + modelo + unidades**, ni para México ni para Puebla.
2. Los datasets transaccionales de Kaggle con el esquema completo son **sintéticos declarados** (A5–A11) o de **procedencia no documentada** (A2–A4, A12). No pueden presentarse como ventas reales.
3. Los datos reales de mercado disponibles libremente son **envíos de fabricantes (*shipments*)**, **trimestrales o anuales**, **por marca (no por modelo)** y **globales** (C1–C4). Con 12–20 trimestres por marca no hay volumen suficiente para comparar modelos de ML de forma robusta, y el objetivo cambiaría a "pronóstico de envíos", no de ventas.
4. Los datos mensuales por modelo existen (Counterpoint Model Tracker), pero son **de pago**.

## 5. Recomendación

| Opción | Objetivo del modelo | Validez de los resultados | Requisito |
|---|---|---|---|
| **1 (recomendada)** | Ventas reales (*sell-through*) por marca/modelo/mes | Resultados reales para esa población | Historial POS de un comercio de Puebla, ≥ 24 meses, con autorización escrita y anonimizado |
| 2 | Envíos de fabricantes por marca/trimestre | Reales, pero **no son ventas** | Usar C1/C3 (con atribución a Counterpoint) |
| 3 | Demostración de la plataforma | **Ninguna métrica es resultado real** | Usar A2 (procedencia no verificada) o datos sintéticos propios en `data/sample_synthetic/`, etiquetados |

Decisión práctica propuesta: **construir la plataforma con la opción 3 claramente etiquetada como datos de demostración**, diseñada para que el ETL acepte el POS real (opción 1) sin cambios de código, y añadir la opción 2 como módulo complementario de contexto de mercado. Las métricas solo se presentarán como "resultados reales" cuando se entrene con la opción 1.

## 6. Cobertura de marcas de interés

| Marca | A2 (demo) | C1–C4 (envíos globales) | México (notas públicas) |
|---|---|---|---|
| Apple, Samsung, Xiaomi, OPPO, vivo | Por confirmar al descargar | Sí (según ficha) | Apple, Samsung, Xiaomi, OPPO citadas |
| Motorola | Por confirmar | No como columna propia en C4 | Sí |
| Huawei | Por confirmar | Sí en C4 | No citada |
| Google Pixel | Por confirmar | No (incluido en "otros") | No citada |
