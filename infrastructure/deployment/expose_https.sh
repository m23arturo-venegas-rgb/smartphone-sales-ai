#!/usr/bin/env bash
# Publica el dashboard por HTTPS (nginx + Let's Encrypt). Acceso público SIN contraseña por decisión del usuario;
# con PROTECT=1 se exige usuario y contraseña. Se ejecuta DENTRO de la instancia:
#   sudo bash infrastructure/deployment/expose_https.sh <dominio>      p. ej. 98-93-214-173.nip.io
# Requisitos previos (autorizados por el usuario): Security Group con 80/tcp y 443/tcp abiertos.
# - El dashboard sigue escuchando solo en 127.0.0.1:8501; nginx es el único punto de entrada.
# - La API (8000) y PostgreSQL (5432) NO se publican.
# - Límite de peticiones por IP (limit_req) para mitigar abusos.
# - Con PROTECT=1 la contraseña se genera aleatoriamente y se muestra una sola vez (bcrypt en /etc/nginx).
set -euo pipefail

DOMAIN="${1:?Indica el dominio, p. ej. 98-93-214-173.nip.io}"
WEB_USER="${WEB_USER:-demo}"
PROTECT="${PROTECT:-0}"
HTPASSWD=/etc/nginx/smartphone.htpasswd
SITE=/etc/nginx/sites-available/smartphone-dashboard

echo "==> Paquetes"
apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y nginx certbot python3-certbot-nginx apache2-utils

echo "==> Usuario y contraseña del sitio"
NEW_PASS=""
AUTH=""
if [ "$PROTECT" = 1 ]; then
  AUTH="auth_basic \"SmartphoneSales AI\"; auth_basic_user_file ${HTPASSWD};"
fi
if [ "$PROTECT" = 1 ] && [ ! -f "$HTPASSWD" ]; then
  NEW_PASS="$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')"
  htpasswd -B -b -c "$HTPASSWD" "$WEB_USER" "$NEW_PASS" >/dev/null
  chown root:www-data "$HTPASSWD"; chmod 640 "$HTPASSWD"
fi

echo "==> Sitio nginx"
cat > "$SITE" <<EOF
limit_req_zone \$binary_remote_addr zone=smartphone:10m rate=10r/s;
map \$http_upgrade \$connection_upgrade { default upgrade; '' close; }
server {
    listen 80;
    listen [::]:80;
    server_name ${DOMAIN};
    server_tokens off;

    location /.well-known/acme-challenge/ { root /var/www/html; }

    location / {
        ${AUTH}
        limit_req zone=smartphone burst=100 nodelay;
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection \$connection_upgrade;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 86400;
    }
}
EOF
ln -sf "$SITE" /etc/nginx/sites-enabled/smartphone-dashboard
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl enable --now nginx
systemctl reload nginx

echo "==> Certificado HTTPS (Let's Encrypt) y redirección de HTTP a HTTPS"
certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos --register-unsafely-without-email --redirect
sed -i 's/^\(\s*listen 443 ssl;.*\)$/\1\n    add_header Strict-Transport-Security "max-age=86400" always;/' "$SITE" || true
nginx -t && systemctl reload nginx

echo "==> Listo: https://${DOMAIN}"
if [ -n "$NEW_PASS" ]; then
  echo "Usuario: ${WEB_USER}"
  echo "Contraseña (se muestra solo esta vez): ${NEW_PASS}"
fi
