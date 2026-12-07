#!/usr/bin/env bash
# Instala SmartphoneSales AI en una instancia Ubuntu 24.04 (EC2). Se ejecuta DENTRO de la instancia:
#   sudo bash infrastructure/deployment/setup_ubuntu.sh
# - PostgreSQL local escuchando solo en localhost (no se abre al público).
# - API FastAPI en 127.0.0.1:8000 (solo accesible desde la propia instancia o por túnel SSH).
# - Dashboard Streamlit en 127.0.0.1:8501 (acceso por túnel SSH; el Security Group solo abre 22/tcp).
# - Secretos en /etc/smartphone-sales/app.env (root:smartphone, 640). No se guardan en el repositorio.
# - Acceso a S3 mediante el rol de la instancia (LabInstanceProfile); sin claves de AWS.
set -euo pipefail

APP_USER=smartphone
APP_DIR=/opt/smartphone-sales-ai
ENV_DIR=/etc/smartphone-sales
SRC_DIR="$(cd "$(dirname "$0")/../.." && pwd)"

echo "==> Paquetes del sistema"
apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-venv python3-pip postgresql postgresql-contrib rsync

echo "==> Swap de 2 GB (t3.small tiene 2 GB de RAM; el entrenamiento la necesita)"
if [ ! -f /swapfile ]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo "/swapfile none swap sw 0 0" >> /etc/fstab
fi

echo "==> Usuario de servicio y código"
id -u "$APP_USER" >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin "$APP_USER"
mkdir -p "$APP_DIR"
rsync -a --delete --exclude ".venv" --exclude ".git" --exclude ".env" --exclude "*.db" "$SRC_DIR/" "$APP_DIR/"
chown -R "$APP_USER:$APP_USER" "$APP_DIR"

echo "==> PostgreSQL (solo localhost)"
systemctl enable --now postgresql
DB_PASS="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='smartphone_app'" | grep -q 1; then
  sudo -u postgres psql -v ON_ERROR_STOP=1 -c "CREATE ROLE smartphone_app LOGIN PASSWORD '${DB_PASS}';"
  sudo -u postgres psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE smartphone_sales OWNER smartphone_app;"
  NEW_DB_PASS=1
fi

echo "==> Variables de entorno protegidas"
mkdir -p "$ENV_DIR"
if [ ! -f "$ENV_DIR/app.env" ]; then
  [ "${NEW_DB_PASS:-0}" = 1 ] || { echo "ERROR: el rol ya existía y no hay app.env; restablece la contraseña manualmente."; exit 1; }
  API_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
  cat > "$ENV_DIR/app.env" <<EOF
APP_ENV=production
DATA_SOURCE=demo
DATABASE_URL=postgresql+psycopg://smartphone_app:${DB_PASS}@127.0.0.1:5432/smartphone_sales
API_KEY=${API_KEY}
API_BASE_URL=http://127.0.0.1:8000
CORS_ORIGINS=http://127.0.0.1:8501
MLFLOW_TRACKING_URI=sqlite:///${APP_DIR}/mlflow.db
AWS_REGION=us-east-1
S3_BUCKET=${S3_BUCKET:-}
LOG_LEVEL=INFO
EOF
fi
chown root:"$APP_USER" "$ENV_DIR/app.env"
chmod 640 "$ENV_DIR/app.env"

echo "==> Entorno virtual y dependencias"
sudo -u "$APP_USER" python3 -m venv "$APP_DIR/.venv"
sudo -u "$APP_USER" "$APP_DIR/.venv/bin/pip" install --upgrade pip -q
sudo -u "$APP_USER" "$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt" -q

echo "==> Datos, modelo y base de datos (datos SINTÉTICOS de demostración)"
run_app() { sudo -u "$APP_USER" bash -c "set -a; source $ENV_DIR/app.env; set +a; cd $APP_DIR; $*"; }
run_app ".venv/bin/python scripts/generate_synthetic_data.py"
run_app ".venv/bin/python scripts/run_etl.py --source demo"
[ -f "$APP_DIR/models/demo/latest.json" ] || run_app ".venv/bin/python scripts/train_model.py --source demo"
run_app ".venv/bin/python scripts/load_database.py --source demo"

echo "==> Servicios systemd"
install -m 644 "$APP_DIR/infrastructure/deployment/smartphone-api.service" /etc/systemd/system/
install -m 644 "$APP_DIR/infrastructure/deployment/smartphone-dashboard.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now smartphone-api smartphone-dashboard

echo "==> Verificación"
sleep 5
curl -fsS http://127.0.0.1:8000/health && echo
curl -fsS http://127.0.0.1:8501/_stcore/health && echo
echo "Listo. Túnel: ssh -L 8501:127.0.0.1:8501 -L 8000:127.0.0.1:8000 ubuntu@<IP_PUBLICA>  → http://localhost:8501"
