"""
==============================================================================
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Script: pipelines/pipeline3_deploy_ecs.py
Descripción: Ejecuta el Pipeline 3 (Despliegue Continuo en Amazon ECS Fargate).
             1. Obtiene automáticamente la URL fija del Application Load Balancer (ALB).
             2. Fuerza actualización rolling update en svc-backend y svc-frontend.
             3. Espera a que ambos servicios alcancen estado estable (services-stable).
             4. Ejecuta Healthchecks HTTP 200 contra la URL fija del ALB (/, /api/health, /docs).
Dependencia: Requiere haber ejecutado Pipeline 1 (--apply) y Pipeline 2.
Uso:
  - Pre-flight check ($0.00): python pipelines/pipeline3_deploy_ecs.py --dry-run
  - Despliegue real en ECS:   python pipelines/pipeline3_deploy_ecs.py
  - Solo esperar y validar:   python pipelines/pipeline3_deploy_ecs.py --skip-update
==============================================================================
"""

import argparse
import sys
import time
import urllib.request
import boto3
from botocore.exceptions import ClientError, WaiterError

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REGION = "us-east-2"
CLUSTER_NAME = "devops-final-cluster"
BACKEND_SERVICE = "svc-backend"
FRONTEND_SERVICE = "svc-frontend"
ALB_NAME = "devops-final-alb"


def get_alb_dns_name(elbv2_client, alb_name: str) -> str:
    """Obtiene automáticamente el DNS público fijo del Application Load Balancer."""
    resp = elbv2_client.describe_load_balancers(Names=[alb_name])
    lbs = resp.get("LoadBalancers", [])
    if not lbs:
        raise RuntimeError(f"No se encontró el Application Load Balancer '{alb_name}'.")
    return lbs[0]["DNSName"]


def verify_http_endpoint(url: str, description: str, retries: int = 12, delay: int = 5) -> bool:
    print(f"\n>>> Verificando Healthcheck HTTP: {description}")
    print(f"    URL: {url}")
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "DevOps-Pipeline-3-Verifier"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = resp.read().decode("utf-8", errors="ignore")
                print(f"    [Intento {attempt}/{retries}] HTTP {resp.status} OK ({len(body)} bytes)")
                return True
        except Exception as e:
            print(f"    [Intento {attempt}/{retries}] Esperando disponibilidad ({e})...")
            time.sleep(delay)
    return False


def main():
    parser = argparse.ArgumentParser(description="Pipeline 3: Despliegue Continuo en Amazon ECS Fargate (ALB)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida conectividad con la API de ECS en us-east-2 sin modificar recursos ($0.00).",
    )
    parser.add_argument(
        "--skip-update",
        action="store_true",
        help="Omite forceNewDeployment (útil cuando GitHub Actions ya ejecutó aws ecs update-service y wait).",
    )
    args = parser.parse_args()

    print("=" * 76)
    print("PIPELINE 3: DESPLIEGUE CONTINUO EN AMAZON ECS FARGATE + ALB (us-east-2)")
    print("=" * 76)

    ecs = boto3.client("ecs", region_name=REGION)
    elbv2 = boto3.client("elbv2", region_name=REGION)

    if args.dry_run:
        clusters = ecs.list_clusters().get("clusterArns", [])
        print(f"[DRY-RUN $0.00] Conexión con Amazon ECS en {REGION} verificada exitosamente.")
        print(f"Clústeres activos actualmente en la cuenta: {len(clusters)} (Costo actual: $0.00/hora)")
        print("Cuando ejecutes Pipeline 1 (--apply) y Pipeline 2, corre este script sin --dry-run.")
        return

    # Paso 1: Verificar que el clúster, los servicios ECS y el ALB existan
    try:
        res_services = ecs.describe_services(
            cluster=CLUSTER_NAME, services=[BACKEND_SERVICE, FRONTEND_SERVICE]
        )
        active_services = [s for s in res_services.get("services", []) if s.get("status") == "ACTIVE"]
        if len(active_services) < 2:
            raise RuntimeError("Los servicios ECS no están activos todavía.")
        alb_dns_name = get_alb_dns_name(elbv2, ALB_NAME)
        print(f"\n✔ Application Load Balancer detectado: http://{alb_dns_name}")
    except (ClientError, RuntimeError) as e:
        print("\n[DEPENDENCIA DETECTADA] El clúster ECS o el ALB aún no existen en AWS.")
        print("Asegúrate de haber ejecutado primero:")
        print("  1. python pipelines/pipeline1_infra.py --apply")
        print("  2. python pipelines/pipeline2_build_ecr.py")
        print(f"Detalle: {e}")
        sys.exit(1)

    # Paso 2: Forzar nuevo despliegue (Rolling Update zero-downtime) si no se pasó --skip-update
    if not args.skip_update:
        print(f"\n>>> [1/3] Ejecutando Rolling Update en '{BACKEND_SERVICE}' y '{FRONTEND_SERVICE}'...")
        ecs.update_service(cluster=CLUSTER_NAME, service=BACKEND_SERVICE, forceNewDeployment=True)
        print(f"    ✔ Servicio '{BACKEND_SERVICE}' actualizado (--force-new-deployment)")

        ecs.update_service(cluster=CLUSTER_NAME, service=FRONTEND_SERVICE, forceNewDeployment=True)
        print(f"    ✔ Servicio '{FRONTEND_SERVICE}' actualizado (--force-new-deployment)")
    else:
        print("\n>>> [1/3] Rolling Update ya disparado por el workflow; continuando con estabilización...")

    # Paso 3: Esperar a que ECS complete el rolling update (equivalente a `aws ecs wait services-stable`)
    print("\n>>> [2/3] Esperando estabilización de servicios en AWS Fargate (services-stable)...")
    try:
        waiter = ecs.get_waiter("services_stable")
        waiter.wait(
            cluster=CLUSTER_NAME,
            services=[BACKEND_SERVICE, FRONTEND_SERVICE],
            WaiterConfig={"Delay": 15, "MaxAttempts": 40},
        )
        print("    ✔ Ambos servicios alcanzaron estado estable (RUNNING y saludables en el ALB).")
    except WaiterError as e:
        print(f"\n[ERROR] Tiempo de espera agotado esperando estabilización de servicios ECS: {e}")
        sys.exit(1)

    # Paso 4: Verificar Healthchecks HTTP 200 contra la URL fija del ALB
    base_url = f"http://{alb_dns_name}"
    print("\n>>> [3/3] Ejecutando pruebas automáticas de salud contra la URL fija del ALB...")
    ok_frontend = verify_http_endpoint(
        f"{base_url}/",
        "Interfaz Web Frontend vía ALB (Nginx Puerto 80)",
    )
    ok_health = verify_http_endpoint(
        f"{base_url}/api/health",
        "Backend API Healthcheck vía ALB -> Nginx -> ECS Service Connect (/api/health)",
    )
    ok_docs = verify_http_endpoint(
        f"{base_url}/docs",
        "Swagger UI Docs vía ALB -> Nginx -> ECS Service Connect (/docs)",
    )

    if not (ok_frontend and ok_health and ok_docs):
        print("\n[ERROR] Uno o más Healthchecks HTTP contra el ALB fallaron.")
        sys.exit(1)

    print("\n" + "=" * 76)
    print("✅ PIPELINE 3 COMPLETADO: APLICACIÓN 100% OPERATIVA DETRÁS DEL ALB FIJO")
    print("=" * 76)
    print("\n" + "─" * 76)
    print("🌐 URL PÚBLICA FIJA LISTA PARA LA DEMOSTRACIÓN (NO CAMBIA ENTRE DESPLIEGUES):")
    print("─" * 76)
    print(f"👉 APLICACIÓN WEB (FRONTEND):     {base_url}")
    print(f"👉 SWAGGER UI DOCS (BACKEND):     {base_url}/docs")
    print(f"👉 API HEALTHCHECK (JSON):         {base_url}/api/health")
    print("─" * 76 + "\n")

    try:
        with open("urls_despliegue.txt", "w", encoding="utf-8") as f:
            f.write(f"ALB_DNS_NAME={alb_dns_name}\n")
            f.write(f"FRONTEND_URL={base_url}\n")
            f.write(f"BACKEND_DOCS={base_url}/docs\n")
            f.write(f"BACKEND_HEALTH={base_url}/api/health\n")
    except Exception:
        pass

    print("=" * 76)
    print("💡 RECUERDA: Al finalizar tu demo, apaga todo para volver a $0.00/h:")
    print("   py pipelines/destroy_infra.py   (o en PowerShell: .\\pipelines\\destroy-infra.ps1)")
    print("=" * 76)


if __name__ == "__main__":
    main()
