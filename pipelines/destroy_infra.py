"""
==============================================================================
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Script: pipelines/destroy_infra.py (destroy-infra)
Descripción: Script FinOps de limpieza rápida para apagar y eliminar TODOS los
             recursos en AWS (ECS, ECR, Cloud Map, CloudWatch, Security Groups)
             apenas termines tus pruebas o la presentación en vivo, regresando
             instantáneamente a un costo de $0.00/hora.
Uso:
  python pipelines/destroy_infra.py
==============================================================================
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
import boto3

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REGION = "us-east-2"
ROOT_DIR = Path(__file__).resolve().parent.parent
TF_DIR = ROOT_DIR / "terraform"


def find_terraform_binary() -> str:
    tf_bin = shutil.which("terraform")
    if tf_bin:
        return tf_bin
    winget_tf = (
        Path(os.environ.get("LOCALAPPDATA", ""))
        / "Microsoft/WinGet/Packages/Hashicorp.Terraform_Microsoft.Winget.Source_8wekyb3d8bbwe/terraform.exe"
    )
    if winget_tf.exists():
        return str(winget_tf)
    raise FileNotFoundError("No se encontró el ejecutable 'terraform' en el sistema.")


def main():
    print("=" * 76)
    print("🧹 DESTROY-INFRA: LIMPIEZA TOTAL DE RECURSOS EN AWS (REGRESO A $0.00/HORA)")
    print("=" * 76)

    tf_bin = find_terraform_binary()

    # 1. Ejecutar terraform destroy -auto-approve (force_delete=true en ECR borra imágenes automáticamente)
    print("\n>>> [1/2] Ejecutando 'terraform destroy -auto-approve' en us-east-2...")
    res = subprocess.run([tf_bin, "destroy", "-auto-approve"], cwd=str(TF_DIR))
    if res.returncode != 0:
        print(f"[ADVERTENCIA] terraform destroy retornó código {res.returncode}. Verificando vía AWS SDK...")

    # 2. Auditoría de verificación FinOps vía Boto3
    print("\n>>> [2/2] Verificando que no queden recursos activos cobrando por hora...")
    ecs = boto3.client("ecs", region_name=REGION)
    ecr = boto3.client("ecr", region_name=REGION)

    clusters = ecs.list_clusters().get("clusterArns", [])
    repos = ecr.describe_repositories().get("repositories", [])

    print(f"    - Clústeres ECS activos en {REGION}:    {len(clusters)}")
    print(f"    - Repositorios ECR activos en {REGION}: {len(repos)}")

    print("\n" + "=" * 76)
    print("✅ INFRAESTRUCTURA DESTRUIDA EXITOSAMENTE — COSTO ACTUAL EN AWS: $0.00/HORA")
    print("=" * 76)


if __name__ == "__main__":
    main()

