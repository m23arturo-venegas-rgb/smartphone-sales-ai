"""Sincroniza las capas del proyecto con S3. POR DEFECTO SOLO MUESTRA EL PLAN (dry-run).

Uso:
  python scripts/sync_s3.py --source demo                       # plan, sin red
  python scripts/sync_s3.py --source demo --check               # verifica seguridad del bucket (solo lectura)
  python scripts/sync_s3.py --source demo --execute             # sube (requiere S3_BUCKET y autorización)
Credenciales: perfil AWS_PROFILE o rol IAM de la instancia. Nunca claves en código.
"""

import argparse
import os

import _bootstrap  # noqa: F401

from infrastructure.aws.s3_storage import bucket_security_status, make_client, plan_uploads, upload
from ml.config import PROJECT_ROOT, SOURCES

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="demo", choices=sorted(SOURCES))
    ap.add_argument("--bucket", default=os.getenv("S3_BUCKET", ""))
    ap.add_argument("--include-pos", action="store_true", help="permite subir datos POS reales (requiere permiso)")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    items = plan_uploads(PROJECT_ROOT, a.source, include_pos=a.include_pos)
    print(f"Plan: {len(items)} archivos -> s3://{a.bucket or '<S3_BUCKET sin definir>'}/")
    for it in items[:15]:
        print(f"  {it.local.relative_to(PROJECT_ROOT)} -> {it.key}")
    if len(items) > 15:
        print(f"  ... y {len(items) - 15} más")
    if not (a.check or a.execute):
        print("Dry-run: no se contactó AWS. Usa --check o --execute.")
        raise SystemExit(0)
    if not a.bucket:
        raise SystemExit("Define S3_BUCKET o --bucket")
    client = make_client(os.getenv("AWS_PROFILE") or None, os.getenv("AWS_REGION", "us-east-1"))
    sec = bucket_security_status(client, a.bucket)
    print("Seguridad del bucket:", sec)
    if a.execute:
        if not (sec.get("public_access_blocked") and sec.get("encryption")):
            raise SystemExit("El bucket no tiene acceso público bloqueado y cifrado: no se sube nada.")
        print(f"Subidos: {upload(client, a.bucket, items)} archivos")
