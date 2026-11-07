"""
==============================================================================
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Script: pipelines/pipeline2_build_ecr.py
Descripción: Ejecuta el Pipeline 2 (Construcción de imágenes Docker de Frontend
             y Backend, etiquetado con :latest + :<git-sha> y publicación en ECR).
Dependencia: Para publicar en AWS ECR, requiere haber ejecutado primero el
             Pipeline 1 con --apply (`python pipelines/pipeline1_infra.py --apply`).
Uso:
  - Compilación Local ($0.00): python pipelines/pipeline2_build_ecr.py --local-only
  - Build & Push a Amazon ECR: python pipelines/pipeline2_build_ecr.py
==============================================================================
"""

import argparse
import base64
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REGION = "us-east-2"
BACKEND_REPO = "devops-final-backend"
FRONTEND_REPO = "devops-final-frontend"

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = ROOT_DIR / "aplicacion"


def get_git_short_sha() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip()
    except Exception:
        return datetime.now().strftime("v%Y%m%d%H%M")


def run_cmd(cmd: list, cwd: Path, desc: str):
    print(f"\n>>> {desc}")
    print(f"    $ {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(cwd))
    if res.returncode != 0:
        print(f"[ERROR] Falló el comando con código {res.returncode}")
        sys.exit(res.returncode)


def main():
    parser = argparse.ArgumentParser(description="Pipeline 2: Build Docker & Push a Amazon ECR")
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Solo compila y etiqueta las imágenes localmente sin hacer push a Amazon ECR ($0.00).",
    )
    args = parser.parse_args()

    print("=" * 76)
    print("PIPELINE 2: CONSTRUCCIÓN DOCKER Y PUBLICACIÓN EN AMAZON ECR (us-east-2)")
    print("=" * 76)

    sts = boto3.client("sts", region_name=REGION)
    identity = sts.get_caller_identity()
    account_id = identity["Account"]
    ecr_registry = f"{account_id}.dkr.ecr.{REGION}.amazonaws.com"
    git_sha = get_git_short_sha()

    print(f"Cuenta AWS:       {account_id} ({identity['Arn']})")
    print(f"Registro ECR:     {ecr_registry}")
    print(f"Etiqueta Git SHA: {git_sha} (+ latest)")

    # Paso 1: Ejecutar pruebas unitarias del Backend antes de construir la imagen
    run_cmd(
        [sys.executable, "test_backend.py"],
        APP_DIR / "backend",
        "[1/5] Ejecutando pruebas unitarias del Backend (FastAPI)...",
    )

    # Paso 2: Construir y etiquetar imagen Backend
    backend_ecr_uri = f"{ecr_registry}/{BACKEND_REPO}"
    run_cmd(
        [
            "docker",
            "build",
            "-t",
            f"{BACKEND_REPO}:latest",
            "-t",
            f"{BACKEND_REPO}:{git_sha}",
            "-t",
            f"{backend_ecr_uri}:latest",
            "-t",
            f"{backend_ecr_uri}:{git_sha}",
            "./backend",
        ],
        APP_DIR,
        f"[2/5] Construyendo y etiquetando imagen Docker del Backend ({BACKEND_REPO})...",
    )

    # Paso 3: Construir y etiquetar imagen Frontend
    frontend_ecr_uri = f"{ecr_registry}/{FRONTEND_REPO}"
    run_cmd(
        [
            "docker",
            "build",
            "-t",
            f"{FRONTEND_REPO}:latest",
            "-t",
            f"{FRONTEND_REPO}:{git_sha}",
            "-t",
            f"{frontend_ecr_uri}:latest",
            "-t",
            f"{frontend_ecr_uri}:{git_sha}",
            "./frontend",
        ],
        APP_DIR,
        f"[3/5] Construyendo y etiquetando imagen Docker del Frontend ({FRONTEND_REPO})...",
    )

    if args.local_only:
        print("\n" + "=" * 76)
        print("✅ PIPELINE 2 (MODO LOCAL $0.00) COMPLETADO EXITOSAMENTE")
        print("   Imágenes construidas y etiquetadas localmente:")
        print(f"   - {backend_ecr_uri}:latest  |  :{git_sha}")
        print(f"   - {frontend_ecr_uri}:latest |  :{git_sha}")
        print("=" * 76)
        return

    # Paso 4: Verificar que los repositorios ECR existan (creados por Pipeline 1) y hacer Login
    ecr = boto3.client("ecr", region_name=REGION)
    try:
        ecr.describe_repositories(repositoryNames=[BACKEND_REPO, FRONTEND_REPO])
    except ClientError as e:
        print("\n[DEPENDENCIA DETECTADA] Los repositorios de Amazon ECR aún no existen en AWS.")
        print("Para publicar en ECR, primero debes ejecutar el Pipeline 1 con --apply:")
        print("    python pipelines/pipeline1_infra.py --apply")
        print(f"Detalle técnico: {e}")
        sys.exit(1)

    print("\n>>> [4/5] Autenticando Docker CLI contra Amazon ECR...")
    auth = ecr.get_authorization_token()
    auth_data = auth["authorizationData"][0]
    token = base64.b64decode(auth_data["authorizationToken"]).decode("utf-8")
    username, password = token.split(":", 1)

    login_proc = subprocess.run(
        ["docker", "login", "--username", username, "--password-stdin", ecr_registry],
        input=password,
        text=True,
    )
    if login_proc.returncode != 0:
        print("[ERROR] Falló el inicio de sesión en Amazon ECR.")
        sys.exit(1)

    # Paso 5: Publicar (Push) ambas imágenes y etiquetas en Amazon ECR
    for tag in ["latest", git_sha]:
        run_cmd(
            ["docker", "push", f"{backend_ecr_uri}:{tag}"],
            APP_DIR,
            f"[5/5] Publicando {BACKEND_REPO}:{tag} en Amazon ECR...",
        )
        run_cmd(
            ["docker", "push", f"{frontend_ecr_uri}:{tag}"],
            APP_DIR,
            f"[5/5] Publicando {FRONTEND_REPO}:{tag} en Amazon ECR...",
        )

    print("\n" + "=" * 76)
    print("✅ PIPELINE 2 COMPLETADO: IMÁGENES PUBLICADAS EN AMAZON ECR")
    print(f"   - Backend:  {backend_ecr_uri}:latest (y :{git_sha})")
    print(f"   - Frontend: {frontend_ecr_uri}:latest (y :{git_sha})")
    print("Siguiente paso: Ejecuta 'python pipelines/pipeline3_deploy_ecs.py'")
    print("=" * 76)


if __name__ == "__main__":
    main()

