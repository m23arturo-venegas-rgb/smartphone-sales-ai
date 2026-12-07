"""Aprovisionamiento en AWS Academy. POR DEFECTO SOLO MUESTRA EL PLAN; crear recursos exige --confirm.

Uso:
  python scripts/provision_aws.py plan                               # sin cambios (solo lectura)
  python scripts/provision_aws.py bucket --name <bucket> --confirm   # bucket privado, cifrado, versionado
  python scripts/provision_aws.py ec2 --my-ip <IP>/32 --confirm      # SG mínimo + instancia Ubuntu t3.small
  python scripts/provision_aws.py status                             # estado de lo creado (solo lectura)

Credenciales: perfil AWS_PROFILE (por defecto 'academy'). No se crean claves ni roles: se usa el
LabInstanceProfile existente (AWS Academy no permite iam:CreateRole). Nada se elimina ni se detiene
automáticamente.
"""

from __future__ import annotations

import argparse
import ipaddress
import os
import sys

import _bootstrap  # noqa: F401
import boto3

from infrastructure.aws.s3_storage import bucket_security_status, create_bucket_secure

REGION = os.getenv("AWS_REGION", "us-east-1")
PROFILE = os.getenv("AWS_PROFILE", "academy")
TAG = {"Key": "Project", "Value": "SmartphoneSalesAI"}
SG_NAME = "smartphone-sales-ai-sg"
INSTANCE_TYPE = "t3.small"
VOLUME_GB = 20
KEY_NAME = "vockey"
INSTANCE_PROFILE = "LabInstanceProfile"
UBUNTU_FILTER = "ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"
CANONICAL = "099720109477"

PLAN = f"""
PLAN DE DESPLIEGUE — región {REGION} (cuenta AWS Academy, perfil '{PROFILE}')

Recursos a crear (solo con --confirm):
  1. Bucket S3 privado: Block Public Access, cifrado SSE-S3 (AES256), versionado. Prefijos:
     raw/ processed/ curated/ models/ reports/  (solo datos SINTÉTICOS; POS real nunca sin permiso).
  2. Security Group '{SG_NAME}' en la VPC por defecto:
       - 22/tcp (SSH) solo desde la IP autorizada /32.
       - Sin reglas para 8501 (Streamlit), 8000 (API) ni 5432 (PostgreSQL): se usan por túnel SSH.
  3. Instancia EC2 {INSTANCE_TYPE} Ubuntu 24.04 LTS, EBS gp3 {VOLUME_GB} GB cifrado, IMDSv2 obligatorio,
     créditos de CPU en modo 'standard' (sin cargos por ráfaga), llave '{KEY_NAME}',
     perfil de instancia '{INSTANCE_PROFILE}' (acceso a S3 sin claves). IP pública automática (sin Elastic IP).

Costo estimado (listas públicas de precios de AWS, us-east-1, publicadas 2026-11/12):
  - t3.small Linux on-demand   0.0208 USD/h  (solo encendida)
  - IPv4 pública                0.005  USD/h  (solo encendida; se libera al detenerla)
  - EBS gp3 20 GB               0.08 USD/GB-mes → 1.60 USD/mes (también detenida)
  - S3 Standard                 0.023 USD/GB-mes; ~3 MB → < 0.01 USD/mes
  - Transferencia               entrada gratis; salida: 100 GB/mes gratis
  ≈ 0.026 USD por hora encendida + 0.053 USD/día de disco → ≈ 0.67 USD/día si estuviera 24 h.
AWS Academy detiene las instancias al terminar la sesión del laboratorio; al reiniciarla cambia la IP pública.
"""


def session():
    return boto3.Session(profile_name=PROFILE, region_name=REGION)


def latest_ubuntu_ami(ec2) -> tuple[str, str]:
    imgs = ec2.describe_images(Owners=[CANONICAL], Filters=[
        {"Name": "name", "Values": [UBUNTU_FILTER]}, {"Name": "state", "Values": ["available"]}])["Images"]
    img = max(imgs, key=lambda i: i["CreationDate"])
    return img["ImageId"], img["Name"]


def validate_ip(cidr: str) -> str:
    net = ipaddress.ip_network(cidr, strict=False)
    if net.prefixlen != 32 or net.version != 4:
        raise SystemExit("--my-ip debe ser una sola IPv4 /32 (no se permite 0.0.0.0/0 ni rangos)")
    return str(net)


def cmd_plan(_):
    print(PLAN)
    ec2 = session().client("ec2")
    ami, name = latest_ubuntu_ami(ec2)
    print(f"AMI a usar: {ami} ({name})")
    existing = ec2.describe_security_groups(Filters=[{"Name": "group-name", "Values": [SG_NAME]}])["SecurityGroups"]
    print(f"Security Group '{SG_NAME}': {'ya existe' if existing else 'no existe (se creará)'}")
    print("\nNo se realizó ningún cambio.")


def cmd_bucket(a):
    if not a.confirm:
        raise SystemExit("Añade --confirm para crear el bucket (operación con costo).")
    s3 = session().client("s3")
    create_bucket_secure(s3, a.name, REGION)
    s3.put_bucket_tagging(Bucket=a.name, Tagging={"TagSet": [TAG]})
    print("Bucket creado:", bucket_security_status(s3, a.name))


def cmd_ec2(a):
    cidr = validate_ip(a.my_ip)
    ec2 = session().client("ec2")
    own_ips = {i.get("PublicIpAddress") for r in ec2.describe_instances()["Reservations"] for i in r["Instances"]}
    if cidr.split("/")[0] in own_ips:
        raise SystemExit(f"{cidr} es la IP pública de una instancia de esta cuenta, no la de tu equipo. "
                         "Usa la IP de tu conexión (https://checkip.amazonaws.com).")
    if not a.confirm:
        raise SystemExit("Añade --confirm para crear el Security Group y la instancia (operación con costo).")
    vpc = ec2.describe_vpcs(Filters=[{"Name": "isDefault", "Values": ["true"]}])["Vpcs"][0]["VpcId"]
    sgs = ec2.describe_security_groups(Filters=[{"Name": "group-name", "Values": [SG_NAME]}])["SecurityGroups"]
    if sgs:
        sg_id = sgs[0]["GroupId"]
        print(f"Se reutiliza el SG existente {sg_id} (no se modifican sus reglas).")
    else:
        sg_id = ec2.create_security_group(
            GroupName=SG_NAME, VpcId=vpc, Description="SmartphoneSales AI: SSH solo desde IP autorizada",
            TagSpecifications=[{"ResourceType": "security-group", "Tags": [TAG]}])["GroupId"]
        ec2.authorize_security_group_ingress(GroupId=sg_id, IpPermissions=[
            {"IpProtocol": "tcp", "FromPort": p, "ToPort": p,
             "IpRanges": [{"CidrIp": cidr, "Description": d}]}
            for p, d in ((22, "SSH IP autorizada"),)])
    ami, _ = latest_ubuntu_ami(ec2)
    inst = ec2.run_instances(
        ImageId=ami, InstanceType=INSTANCE_TYPE, MinCount=1, MaxCount=1, KeyName=KEY_NAME,
        SecurityGroupIds=[sg_id], IamInstanceProfile={"Name": INSTANCE_PROFILE},
        MetadataOptions={"HttpTokens": "required", "HttpEndpoint": "enabled"},
        CreditSpecification={"CpuCredits": "standard"},
        BlockDeviceMappings=[{"DeviceName": "/dev/sda1",
                              "Ebs": {"VolumeSize": VOLUME_GB, "VolumeType": "gp3", "Encrypted": True}}],
        TagSpecifications=[{"ResourceType": "instance",
                            "Tags": [TAG, {"Key": "Name", "Value": "smartphone-sales-ai"}]}],
    )["Instances"][0]
    print(f"Instancia {inst['InstanceId']} lanzada; esperando estado 'running'...")
    ec2.get_waiter("instance_running").wait(InstanceIds=[inst["InstanceId"]])
    cmd_status(a)


def cmd_status(_):
    ec2 = session().client("ec2")
    res = ec2.describe_instances(Filters=[{"Name": "tag:Project", "Values": ["SmartphoneSalesAI"]}])
    for r in res["Reservations"]:
        for i in r["Instances"]:
            print(i["InstanceId"], i["InstanceType"], i["State"]["Name"], i.get("PublicIpAddress", "-"))
    if not res["Reservations"]:
        print("No hay instancias del proyecto.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan").set_defaults(fn=cmd_plan)
    b = sub.add_parser("bucket")
    b.add_argument("--name", required=True)
    b.add_argument("--confirm", action="store_true")
    b.set_defaults(fn=cmd_bucket)
    e = sub.add_parser("ec2")
    e.add_argument("--my-ip", required=True, help="tu IP pública en formato x.x.x.x/32")
    e.add_argument("--confirm", action="store_true")
    e.set_defaults(fn=cmd_ec2)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
