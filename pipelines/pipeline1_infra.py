"""
==============================================================================
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Script: pipelines/pipeline1_infra.py
Descripción: Ejecuta el Pipeline 1 (Infraestructura como Código con Terraform).
             Por defecto ejecuta validación en seco (init + validate + plan)
             con COSTO $0.00. Usa --apply para aprovisionar en AWS (us-east-2).
Uso:
  - Modo Seguro ($0.00):  python pipelines/pipeline1_infra.py
  - Modo Despliegue Real: python pipelines/pipeline1_infra.py --apply
==============================================================================
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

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


def run_step(title: str, cmd: list, cwd: Path):
    print(f"\n>>> {title}")
    print(f"    Comando: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(cwd))
    if result.returncode != 0:
        print(f"\n[ERROR] El paso '{title}' falló con código {result.returncode}.")
        sys.exit(result.returncode)


def main():
    parser = argparse.ArgumentParser(description="Pipeline 1: Infraestructura como Código (Terraform)")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Ejecuta 'terraform apply -auto-approve' para crear los recursos reales en AWS.",
    )
    args = parser.parse_args()

    tf_bin = find_terraform_binary()

    print("=" * 76)
    print("PIPELINE 1: INFRAESTRUCTURA COMO CÓDIGO CON TERRAFORM (us-east-2)")
    print("=" * 76)

    # Paso 1: Inicialización de proveedores
    run_step("[1/4] Inicializando Terraform y proveedor AWS...", [tf_bin, "init"], TF_DIR)

    # Paso 2: Validación sintáctica y semántica
    run_step("[2/4] Validando sintaxis y estructura de archivos .tf...", [tf_bin, "validate"], TF_DIR)

    # Paso 3: Plan de ejecución en seco
    run_step(
        "[3/4] Generando Plan de Ejecución contra AWS (Costo $0.00)...",
        [tf_bin, "plan", "-out=tfplan"],
        TF_DIR,
    )

    # Paso 4: Aplicar cambios solo si el usuario pasa --apply
    if args.apply:
        run_step(
            "[4/4] Aprovisionando infraestructura real en AWS (VPC, SG, ECR, ECS Fargate)...",
            [tf_bin, "apply", "-auto-approve", "tfplan"],
            TF_DIR,
        )
        print("\n" + "=" * 76)
        print("✅ PIPELINE 1 COMPLETADO: INFRAESTRUCTURA DESPLEGADA EN AWS (us-east-2)")
        print("Siguiente paso: Ejecuta 'python pipelines/pipeline2_build_ecr.py'")
        print("=" * 76)
    else:
        print("\n" + "=" * 76)
        print("✅ VALIDACIÓN EN SECO DEL PIPELINE 1 COMPLETADA (COSTO EN NUBE: $0.00)")
        print("ℹ️  No se ejecutó 'terraform apply' por regla de control de costos.")
        print("    Cuando estés listo para la demo en vivo, ejecuta:")
        print("    python pipelines/pipeline1_infra.py --apply")
        print("=" * 76)


if __name__ == "__main__":
    main()

