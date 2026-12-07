# Despliegue en AWS Academy — EJECUTADO (2026-12-06/07)

> Recursos creados con autorización explícita del usuario. Estado y evidencias en la sección 5.

## 1. Verificaciones realizadas (solo lectura / `--dry-run`, 2026-12-06)

| Verificación | Resultado |
|---|---|
| Identidad | Rol asumido `voclabs` (AWS Academy), cuenta del laboratorio |
| Región configurada | `us-east-1` |
| `ec2:RunInstances` t3.small con `LabInstanceProfile` (dry-run) | Permitido (`DryRunOperation`) |
| `ec2:CreateSecurityGroup` / `AuthorizeSecurityGroupIngress` (dry-run) | Permitido |
| `s3:CreateBucket`, `PutBucketEncryption`, `PutPublicAccessBlock`, `PutObject` (simulación IAM) | Permitido |
| `iam:CreateRole` (simulación IAM) | **Denegado** → se usa `LabInstanceProfile` / `LabRole` existente |
| Confianza de `LabRole` | Incluye `ec2.amazonaws.com` |
| AMI Ubuntu 24.04 más reciente (Canonical) | `ami-0f3cf53976cd62294` (consulta del 2026-12-06; el script la resuelve en cada ejecución) |
| Recursos ya existentes | Una instancia m4.large ajena al proyecto **encendida**; un bucket del laboratorio; SG `launch-wizard-1/2`, `default`. **No se tocan.** |

## 2. Recursos autorizados por el usuario (2026-12-06) — pendientes de confirmación final

| Recurso | Configuración |
|---|---|
| S3 | `smartphonesales-ai-data-2026` (nombre disponible), privado, Block Public Access, SSE-S3, versionado; prefijos `raw/ processed/ curated/ models/ reports/` |
| Security Group | `smartphone-sales-ai-sg`: **solo 22/tcp** desde la IP del usuario /32. Dashboard (8501), API (8000) y PostgreSQL (5432) **no** se abren: se usan por túnel SSH |
| EC2 | t3.small, Ubuntu 24.04, EBS gp3 20 GB cifrado, IMDSv2, créditos CPU `standard`, llave `vockey`, `LabInstanceProfile`, IP pública automática (sin Elastic IP), swap de 2 GB |

`LabRole` tiene permiso sobre el bucket (simulación IAM: PutObject, GetObject, ListBucket,
GetBucketPublicAccessBlock, GetEncryptionConfiguration → *allowed*), así que la instancia no necesita claves.

### Costos (listas públicas de precios de AWS, us-east-1; la API `pricing` está denegada en AWS Academy)

| Concepto | Precio unitario | Fuente (publicación) |
|---|---|---|
| t3.small Linux on-demand | 0.0208 USD/h | AmazonEC2 (2026-12-03) |
| Créditos CPU T3 excedentes | 0.05 USD/vCPU-h — **no aplica** en modo `standard` | AmazonEC2 |
| EBS gp3 | 0.08 USD/GB-mes | AmazonEC2 |
| IPv4 pública (en uso) | 0.005 USD/h | AmazonVPC (2026-12-04) |
| S3 Standard | 0.023 USD/GB-mes; PUT 0.005 USD/1 000; GET 0.0004 USD/1 000 | AmazonS3 (2026-11-29) |
| Transferencia | Entrada 0; salida a internet 100 GB/mes gratis, luego 0.09 USD/GB | AWSDataTransfer (2026-11-19) |

| Escenario | Cálculo | Total |
|---|---|---|
| Por hora encendida | 0.0208 + 0.005 | 0.026 USD |
| Disco por día (también apagada) | 20 × 0.08 / 30 | 0.053 USD |
| Sesión de laboratorio de 4 h | 4 × 0.026 + 0.053 | ≈ 0.16 USD |
| Día completo encendida | 24 × 0.026 + 0.053 | ≈ 0.67 USD |
| Mes 24/7 (caso extremo) | 730 × 0.026 + 1.60 | ≈ 20.4 USD |
| S3 (≈ 3 MB, ~100 solicitudes) | | < 0.01 USD/mes |
| Transferencia (túnel SSH, subidas) | dentro de los 100 GB gratis | 0 USD |

Corrección: la estimación previa (≈ 0.55 USD/día) omitía el cargo de IPv4 pública.

## 3. Pasos (tras aprobación)

```bash
# 1) Bucket (nombre globalmente único, p. ej. smartphone-sales-ai-<sufijo>)
python scripts/provision_aws.py bucket --name <bucket> --confirm
# 2) Security Group + instancia (tu IP pública /32)
python scripts/provision_aws.py ec2 --my-ip <TU_IP>/32 --confirm   # rechaza IPs de instancias propias
# 3) Copiar el código (sin .env, .venv ni bases locales) e instalar
scp -i labsuser.pem -r <repo> ubuntu@<IP>:~/smartphone-sales-ai
ssh -i labsuser.pem ubuntu@<IP> "cd smartphone-sales-ai && sudo S3_BUCKET=<bucket> bash infrastructure/deployment/setup_ubuntu.sh"
# 4) Verificar
ssh -i labsuser.pem -L 8501:127.0.0.1:8501 -L 8000:127.0.0.1:8000 ubuntu@<IP>
# luego en tu navegador: http://localhost:8501 (dashboard) y http://localhost:8000/docs (API)
# 5) Sincronizar capas a S3 desde la instancia (rol de instancia, sin claves)
python scripts/sync_s3.py --source demo --check && python scripts/sync_s3.py --source demo --execute
```

La llave `labsuser.pem` se descarga del panel de AWS Academy y **no** se guarda en el repositorio (`*.pem` en `.gitignore`).

## 4. Evidencias por recolectar tras el despliegue
- Salida de `provision_aws.py status` (ID, tipo, estado, IP).
- `curl` a `/health` y `/_stcore/health` desde la instancia, y dashboard por túnel SSH.
- Captura del dashboard servido desde EC2.
- `sync_s3.py --check` mostrando bloqueo de acceso público y cifrado.
- `systemctl status smartphone-api smartphone-dashboard`.

## 5. Estado de ejecución

| Fecha | Acción | Resultado verificado |
|---|---|---|
| 2026-12-06 | `provision_aws.py bucket --name smartphonesales-ai-data-2026 --confirm` | Creado en us-east-1; Block Public Access (4/4), SSE-S3 AES256, versionado activado, etiqueta `Project=SmartphoneSalesAI` |
| 2026-12-06 | `sync_s3.py --source demo --execute` | 25 objetos SINTÉTICOS (3.09 MB) en `raw/demo`, `processed/demo`, `curated/demo`, `models/demo`, `reports`; cifrado AES256 por objeto |
| 2026-12-06 | `provision_aws.py ec2 --my-ip <IP del usuario>/32 --confirm` | SG `sg-06573138141901be4` (solo 22/tcp desde la IP del usuario /32); instancia `i-0aae171c078649bcf` t3.small `running`, AMI `ami-0f3cf53976cd62294`, gp3 20 GB cifrado, IMDSv2, créditos `standard`, `LabInstanceProfile`; puerto 22 alcanzable |
| 2026-12-07 01:49 UTC | `setup_ubuntu.sh` (2.º intento) en la instancia | EXIT=0: PostgreSQL 16 en 127.0.0.1:5432, swap 2 GB, venv, datos sintéticos, ETL, **entrenamiento en EC2** (27 candidatos; modelo `demo-20261207014845-xgboost`), carga de 896 filas mensuales |
| 2026-12-07 | Verificación | `smartphone-api` y `smartphone-dashboard` activos; puertos: 22 (público, SG → IP del usuario), 8000/8501/5432 solo en 127.0.0.1; `/health` → `app_env=production, database=ok`; `POST /predictions` sin clave → 401, con clave → 3 meses con intervalo; acceso directo a :8501 desde internet → sin respuesta |
| 2026-12-07 | Métricas de prueba del modelo entrenado en EC2 | MAE 4.230, RMSE 6.042, WAPE 0.323, R² 0.682, cobertura 80 % = 0.689 (prácticamente igual a la ejecución local) |
| 2026-12-07 | `sync_s3.py --execute` desde EC2 con el rol de la instancia (sin `~/.aws`) | 24 objetos subidos; `models/demo/demo-20261207014845-xgboost/` en S3 |
| 2026-12-07 | Dashboard por túnel SSH | `/_stcore/health` ok, HTTP 200; capturas en `reports/evidencias/ec2_resumen.png` y `ec2_evaluacion.png` |
| 2026-12-07 | Acceso desde móvil (autorizado por el usuario): SG +80/tcp y +443/tcp desde 0.0.0.0/0; `expose_https.sh 98-93-214-173.nip.io` | nginx como proxy con usuario/contraseña (bcrypt) y certificado Let's Encrypt (vence 2027-03-07, renovación automática de certbot). Pruebas externas: HTTP→301 a HTTPS; sin contraseña o con contraseña errónea → 401; con contraseña → 200; WebSocket → 101; 8000 y 5432 cerrados desde internet. La contraseña no se guarda en el repositorio |
| 2026-12-07 | A petición del usuario: sin usuario/contraseña; aviso amarillo de datos sintéticos sustituido por la etiqueta discreta "Datos de demostración" | HTTPS → 200 sin credenciales; WebSocket 101; 8000/5432 cerrados; captura móvil `reports/evidencias/movil_resumen.png` |
| 2026-12-07 | Contexto de mercado con datos REALES de IDC (envíos mundiales, 2024-Q4 a 2026-Q3, 48 filas; ver `data/market_context/README.md`); carpeta `frontend/pages` → `frontend/views` (evita el menú automático de Streamlit en enlaces directos) | `/market-context` → 48 filas `MARKET_SHIPMENTS`; capturas `ec2_contexto_mercado.png` y `movil_contexto_mercado.png` |

### Incidencias del despliegue
- 1.er intento de `setup_ubuntu.sh`: `set: pipefail: invalid option name` (finales de línea CRLF de Windows). No se
  aplicó ningún cambio en la instancia. Corrección: archivo convertido a LF y `.gitattributes`
  (`*.sh`, `*.service` → `eol=lf`).
- Dashboard en reinicio continuo: `PermissionError` al leer `/home/smartphone/.streamlit/secrets.toml` por
  `ProtectHome=true`. Corrección sin quitar la protección: `StateDirectory=smartphone-dashboard` y
  `HOME=/var/lib/smartphone-dashboard` en la unidad systemd.

### Acceso al dashboard
- Navegador o celular: **https://98-93-214-173.nip.io** — acceso público sin contraseña (decisión del usuario,
  2026-12-07); límite de 10 peticiones/s por IP (ráfaga 100). Para volver a exigir contraseña: `PROTECT=1 sudo bash expose_https.sh <dominio>`.
- Si AWS Academy reinicia la instancia, cambia la IP pública: el link pasa a ser `https://<IP-con-guiones>.nip.io` y
  hay que volver a ejecutar `expose_https.sh` con el nuevo dominio (y actualizar la regla SSH si cambia tu IP).
- Para cerrar el acceso público: revocar las reglas 80/443 del SG `sg-06573138141901be4`.
