"""Almacenamiento por capas en S3 (raw/processed/curated/models/reports).

S3 aquí es un *data lake* por capas, NO un Data Warehouse analítico: guarda archivos versionados y
artefactos. Las consultas analíticas del sistema se sirven desde PostgreSQL (tablas curated, catálogo,
predicciones y métricas). Ver reports/architecture.md.

Seguridad:
* credenciales solo por perfil de AWS CLI o rol IAM de la instancia (nunca claves en código);
* el bucket debe tener Block Public Access y cifrado SSE-S3; ``create_bucket_secure`` lo configura;
* los datos POS reales NO se suben salvo que se indique explícitamente (``include_pos=True``).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

LAYERS = ("raw", "processed", "curated", "models", "reports")


@dataclass
class UploadItem:
    local: Path
    key: str


def make_client(profile: str | None = None, region: str = "us-east-1"):
    session = boto3.Session(profile_name=profile) if profile else boto3.Session()
    return session.client("s3", region_name=region)


def plan_uploads(project_root: Path, source_key: str, include_pos: bool = False) -> list[UploadItem]:
    """Lista qué se subiría y con qué clave. No toca la red."""
    if source_key == "pos" and not include_pos:
        raise PermissionError("Subir datos POS reales requiere include_pos=True y autorización del comercio")
    data = project_root / "data"
    raw_dir = data / ("sample_synthetic" if source_key == "demo" else "raw/pos")
    mapping = {
        "raw": raw_dir,
        "processed": data / "processed" / source_key,
        "curated": data / "curated" / source_key,
        "models": project_root / "models" / source_key,
        "reports": project_root / "reports",
    }
    items = []
    for layer, base in mapping.items():
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.name != ".gitkeep" and p.suffix not in {".env", ".pem", ".key"}:
                prefix = layer if layer == "reports" else f"{layer}/{source_key}"
                items.append(UploadItem(p, f"{prefix}/{p.relative_to(base).as_posix()}"))
    return items


def upload(client, bucket: str, items: list[UploadItem]) -> int:
    for it in items:
        client.upload_file(str(it.local), bucket, it.key, ExtraArgs={"ServerSideEncryption": "AES256"})
        logger.info("s3://%s/%s", bucket, it.key)
    return len(items)


def bucket_security_status(client, bucket: str) -> dict:
    """Comprobación de solo lectura: acceso público bloqueado y cifrado por defecto."""
    out: dict = {"bucket": bucket}
    try:
        cfg = client.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"]
        out["public_access_blocked"] = all(cfg.values())
    except ClientError as exc:
        out["public_access_blocked"] = False
        out["public_access_error"] = exc.response["Error"]["Code"]
    try:
        rules = client.get_bucket_encryption(Bucket=bucket)["ServerSideEncryptionConfiguration"]["Rules"]
        out["encryption"] = rules[0]["ApplyServerSideEncryptionByDefault"]["SSEAlgorithm"]
    except ClientError as exc:
        out["encryption"] = None
        out["encryption_error"] = exc.response["Error"]["Code"]
    return out


def create_bucket_secure(client, bucket: str, region: str = "us-east-1") -> None:
    """Crea el bucket privado y cifrado. Solo se invoca tras autorización explícita (genera costos)."""
    kwargs = {"Bucket": bucket}
    if region != "us-east-1":
        kwargs["CreateBucketConfiguration"] = {"LocationConstraint": region}
    client.create_bucket(**kwargs)
    client.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True})
    client.put_bucket_encryption(Bucket=bucket, ServerSideEncryptionConfiguration={
        "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]})
    client.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={"Status": "Enabled"})
