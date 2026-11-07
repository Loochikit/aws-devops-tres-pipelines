"""
==============================================================================
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Script: pipelines/test_local_e2e.py
Descripción: Prueba End-to-End (E2E) local de la aplicación Full-Stack
             (Frontend Web + Backend FastAPI REST API) verificando comunicación
             HTTP real en localhost a costo $0.00.
==============================================================================
"""

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

ROOT_DIR = Path(__file__).resolve().parent.parent
PIPELINES_DIR = ROOT_DIR / "pipelines"


def http_json(url: str, method: str = "GET", payload: dict = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def http_text(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, resp.read().decode("utf-8")


def main():
    print("=" * 76)
    print("🧪 PRUEBA E2E LOCAL: FRONTEND + BACKEND EN VIVO (COSTO EN NUBE: $0.00)")
    print("=" * 76)

    base_url = "http://127.0.0.1:8085"
    proc = None

    try:
        status, _ = http_json(f"{base_url}/api/health")
        print(f"[INFO] Stack Full-Stack detectado activo en {base_url} (HTTP {status})")
    except Exception:
        print(f"[INFO] Iniciando servidor Full-Stack (Frontend + Backend) en {base_url} ...")
        proc = subprocess.Popen(
            [sys.executable, "run_local_demo.py"],
            cwd=str(PIPELINES_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(25):
            try:
                status, _ = http_json(f"{base_url}/api/health")
                if status == 200:
                    break
            except Exception:
                time.sleep(0.4)

    try:
        # 1. Probar Interfaz Web del Frontend (GET /)
        status_ui, html_ui = http_text(f"{base_url}/")
        assert status_ui == 200 and "Tres Pipelines DevOps en AWS" in html_ui
        print(f"✔ [1/6] GET / (Frontend UI)    -> HTTP {status_ui} OK | Dashboard HTML cargado ({len(html_ui)} bytes)")

        # 2. Probar Healthcheck (/api/health)
        status, health = http_json(f"{base_url}/api/health")
        assert status == 200 and health["status"] == "healthy"
        print(f"✔ [2/6] GET /api/health        -> HTTP {status} OK | Estado: {health['status']} | Región: {health['region']}")

        # 3. Probar Estado de los 3 Pipelines (/api/pipelines)
        status, pipes = http_json(f"{base_url}/api/pipelines")
        assert status == 200 and len(pipes["pipelines"]) == 3
        print(f"✔ [3/6] GET /api/pipelines     -> HTTP {status} OK | {len(pipes['pipelines'])} Pipelines cargados")

        # 4. Probar Creación CRUD (POST /api/services)
        new_item = {
            "name": "svc-analytics-e2e-verified",
            "component_type": "ECS Fargate Task",
            "version_tag": "v2.0.0-e2e",
            "status": "OPERATIONAL",
            "cpu_Memory": "256 CPU / 512 MB",
            "owner": "E2E Local Test",
        }
        status, created = http_json(f"{base_url}/api/services", method="POST", payload=new_item)
        assert status == 201
        svc_id = created["id"]
        print(f"✔ [4/6] POST /api/services     -> HTTP {status} CREATED | ID #{svc_id}: {created['name']}")

        # 5. Probar Actualización CRUD (PUT /api/services/{id})
        status, updated = http_json(
            f"{base_url}/api/services/{svc_id}",
            method="PUT",
            payload={"status": "DEPLOYING", "version_tag": "v2.0.1-hotfix"},
        )
        assert status == 200 and updated["status"] == "DEPLOYING"
        print(f"✔ [5/6] PUT /api/services/#{svc_id}   -> HTTP {status} OK | Nuevo estado: {updated['status']}")

        # 6. Probar Eliminación CRUD (DELETE /api/services/{id})
        status, deleted = http_json(f"{base_url}/api/services/{svc_id}", method="DELETE")
        assert status == 200
        print(f"✔ [6/6] DELETE /api/services/#{svc_id}-> HTTP {status} OK | Registro eliminado limpiamente")

        print("\n" + "=" * 76)
        print("✅ PRUEBA E2E COMPLETADA: COMUNICACIÓN FRONTEND <-> BACKEND 100% OPERATIVA")
        print("=" * 76)
    finally:
        if proc is not None:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    main()
