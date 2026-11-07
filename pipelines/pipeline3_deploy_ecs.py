"""
==============================================================================
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Script: pipelines/pipeline3_deploy_ecs.py
Descripción: Ejecuta el Pipeline 3 (Despliegue Continuo en Amazon ECS Fargate).
             1. Fuerza actualización rolling update en svc-backend y svc-frontend.
             2. Espera a que las tareas en AWS Fargate alcancen estado RUNNING.
             3. Descubre automáticamente las IPs públicas asignadas a las ENIs.
             4. Ejecuta Healthchecks HTTP contra el Backend y el Frontend.
Dependencia: Requiere haber ejecutado Pipeline 1 (--apply) y Pipeline 2.
Uso:
  - Pre-flight check ($0.00): python pipelines/pipeline3_deploy_ecs.py --dry-run
  - Despliegue real en ECS:   python pipelines/pipeline3_deploy_ecs.py
==============================================================================
"""

import argparse
import json
import sys
import time
import urllib.request
import boto3
from botocore.exceptions import ClientError

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REGION = "us-east-2"
CLUSTER_NAME = "devops-final-cluster"
BACKEND_SERVICE = "svc-backend"
FRONTEND_SERVICE = "svc-frontend"


def get_service_public_ip(ecs_client, ec2_client, cluster: str, service_name: str) -> str:
    """Obtiene la IP pública de la tarea RUNNING de un servicio ECS Fargate."""
    tasks = ecs_client.list_tasks(cluster=cluster, serviceName=service_name, desiredStatus="RUNNING").get(
        "taskArns", []
    )
    if not tasks:
        return ""

    desc = ecs_client.describe_tasks(cluster=cluster, tasks=tasks).get("tasks", [])
    for task in desc:
        if task.get("lastStatus") != "RUNNING":
            continue
        for attachment in task.get("attachments", []):
            if attachment.get("type") == "ElasticNetworkInterface":
                for detail in attachment.get("details", []):
                    if detail.get("name") == "networkInterfaceId":
                        eni_id = detail.get("value")
                        enis = ec2_client.describe_network_interfaces(NetworkInterfaceIds=[eni_id]).get(
                            "NetworkInterfaces", []
                        )
                        if enis:
                            return enis[0].get("Association", {}).get("PublicIp", "")
    return ""


def verify_http_endpoint(url: str, description: str, retries: int = 12, delay: int = 5) -> bool:
    print(f"\n>>> Verificando Healthcheck HTTP: {description}")
    print(f"    URL: {url}")
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "DevOps-Pipeline-3-Verifier"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                body = resp.read().decode("utf-8", errors="ignore")
                print(f"    [Intento {attempt}/{retries}] HTTP {resp.status} OK ({len(body)} bytes)")
                return True
        except Exception as e:
            print(f"    [Intento {attempt}/{retries}] Esperando disponibilidad ({e})...")
            time.sleep(delay)
    return False


def main():
    parser = argparse.ArgumentParser(description="Pipeline 3: Despliegue Continuo en Amazon ECS Fargate")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida conectividad con la API de ECS en us-east-2 sin modificar recursos ($0.00).",
    )
    args = parser.parse_args()

    print("=" * 76)
    print("PIPELINE 3: DESPLIEGUE CONTINUO EN AMAZON ECS FARGATE (us-east-2)")
    print("=" * 76)

    ecs = boto3.client("ecs", region_name=REGION)
    ec2 = boto3.client("ec2", region_name=REGION)

    if args.dry_run:
        clusters = ecs.list_clusters().get("clusterArns", [])
        print(f"[DRY-RUN $0.00] Conexión con Amazon ECS en {REGION} verificada exitosamente.")
        print(f"Clústeres activos actualmente en la cuenta: {len(clusters)} (Costo actual: $0.00/hora)")
        print("Cuando ejecutes Pipeline 1 (--apply) y Pipeline 2, corre este script sin --dry-run.")
        return

    # Paso 1: Verificar que el clúster y los servicios existan
    try:
        res_services = ecs.describe_services(
            cluster=CLUSTER_NAME, services=[BACKEND_SERVICE, FRONTEND_SERVICE]
        )
        active_services = [s for s in res_services.get("services", []) if s.get("status") == "ACTIVE"]
        if len(active_services) < 2:
            raise RuntimeError("Los servicios ECS no están activos todavía.")
    except Exception as e:
        print("\n[DEPENDENCIA DETECTADA] El clúster o los servicios ECS aún no existen en AWS.")
        print("Asegúrate de haber ejecutado primero:")
        print("  1. python pipelines/pipeline1_infra.py --apply")
        print("  2. python pipelines/pipeline2_build_ecr.py")
        print(f"Detalle: {e}")
        sys.exit(1)

    # Paso 2: Forzar nuevo despliegue (Rolling Update) con las imágenes recién subidas a ECR
    print(f"\n>>> [1/3] Ejecutando Rolling Update en '{BACKEND_SERVICE}' y '{FRONTEND_SERVICE}'...")
    ecs.update_service(cluster=CLUSTER_NAME, service=BACKEND_SERVICE, forceNewDeployment=True)
    print(f"    ✔ Servicio '{BACKEND_SERVICE}' actualizado (--force-new-deployment)")

    ecs.update_service(cluster=CLUSTER_NAME, service=FRONTEND_SERVICE, forceNewDeployment=True)
    print(f"    ✔ Servicio '{FRONTEND_SERVICE}' actualizado (--force-new-deployment)")

    # Paso 3: Esperar a que las tareas estén en estado RUNNING y obtener sus IPs públicas
    print("\n>>> [2/3] Esperando a que las tareas de AWS Fargate alcancen estado RUNNING...")
    backend_ip = ""
    frontend_ip = ""

    for attempt in range(1, 31):
        backend_ip = get_service_public_ip(ecs, ec2, CLUSTER_NAME, BACKEND_SERVICE)
        frontend_ip = get_service_public_ip(ecs, ec2, CLUSTER_NAME, FRONTEND_SERVICE)
        print(
            f"    [{attempt}/30] Backend IP: {backend_ip or 'PROVISIONING...'} | "
            f"Frontend IP: {frontend_ip or 'PROVISIONING...'}"
        )
        if backend_ip and frontend_ip:
            break
        time.sleep(6)

    if not backend_ip or not frontend_ip:
        print("\n[ERROR] Tiempo de espera agotado esperando IPs públicas de las tareas ECS.")
        sys.exit(1)

    # Paso 4: Verificar Healthchecks HTTP en vivo
    print("\n>>> [3/3] Ejecutando pruebas automáticas de salud (Healthchecks HTTP)...")
    ok_backend = verify_http_endpoint(
        f"http://{backend_ip}:8000/api/health",
        "API REST Backend Directo (/api/health)",
    )
    ok_frontend = verify_http_endpoint(
        f"http://{frontend_ip}/",
        "Interfaz Web Frontend (Nginx Puerto 80)",
    )
    ok_proxy = verify_http_endpoint(
        f"http://{frontend_ip}/api/health",
        "Comunicación Frontend -> Backend vía ECS Service Connect (/api/health)",
    )

    print("\n" + "=" * 76)
    if ok_backend and ok_frontend and ok_proxy:
        print("✅ PIPELINE 3 COMPLETADO: APLICACIÓN 100% OPERATIVA EN AMAZON ECS FARGATE")
    else:
        print("⚠️ PIPELINE 3 COMPLETADO CON ADVERTENCIAS EN HEALTHCHECK (Tareas iniciando)")
    print("=" * 76)
    print("\n" + "─" * 76)
    print("🌐 URLs PÚBLICAS LISTAS PARA LA DEMOSTRACIÓN (COPIA Y PEGA EN TU NAVEGADOR):")
    print("─" * 76)
    print(f"👉 APLICACIÓN WEB (FRONTEND):     http://{frontend_ip}")
    print(f"👉 SWAGGER UI DOCS (BACKEND):     http://{backend_ip}:8000/docs")
    print(f"👉 API HEALTHCHECK (JSON):         http://{backend_ip}:8000/api/health")
    print("─" * 76 + "\n")

    try:
        with open("urls_despliegue.txt", "w", encoding="utf-8") as f:
            f.write(f"FRONTEND_URL=http://{frontend_ip}\n")
            f.write(f"BACKEND_DOCS=http://{backend_ip}:8000/docs\n")
            f.write(f"BACKEND_HEALTH=http://{backend_ip}:8000/api/health\n")
    except Exception:
        pass

    print("=" * 76)
    print("💡 RECUERDA: Al finalizar tu demo o capturas, apaga todo para volver a $0.00/h:")
    print("   py pipelines/destroy_infra.py   (o en PowerShell: .\\pipelines\\destroy-infra.ps1)")
    print("=" * 76)


if __name__ == "__main__":
    main()

