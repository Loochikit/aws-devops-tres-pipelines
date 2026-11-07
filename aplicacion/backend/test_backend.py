"""
Pruebas unitarias locales del Backend (FastAPI) sin requerir conexión a AWS.
"""

from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "devops-final-backend"
    print("[PASS] GET /api/health ->", data["status"], "| Host:", data["container_hostname"])


def test_pipelines_endpoint():
    response = client.get("/api/pipelines")
    assert response.status_code == 200
    data = response.json()
    assert len(data["pipelines"]) == 3
    print("[PASS] GET /api/pipelines -> 3 pipelines verificados")


def test_crud_services():
    # 1. Listar servicios iniciales
    res_list = client.get("/api/services")
    assert res_list.status_code == 200
    initial_count = len(res_list.json())

    # 2. Crear un nuevo servicio
    new_svc = {
        "name": "test-microservice-canary",
        "component_type": "ECS Fargate Task",
        "version_tag": "v1.2.0-test",
        "status": "OPERATIONAL",
        "cpu_Memory": "256 CPU / 512 MB",
        "owner": "Pytest Suite",
    }
    res_create = client.post("/api/services", json=new_svc)
    assert res_create.status_code == 201
    created = res_create.json()
    svc_id = created["id"]
    assert created["name"] == "test-microservice-canary"

    # 3. Actualizar estado del servicio
    res_update = client.put(f"/api/services/{svc_id}", json={"status": "DEPLOYING", "version_tag": "v1.2.1"})
    assert res_update.status_code == 200
    assert res_update.json()["status"] == "DEPLOYING"

    # 4. Eliminar el servicio de prueba
    res_delete = client.delete(f"/api/services/{svc_id}")
    assert res_delete.status_code == 200

    # 5. Verificar conteo final
    res_final = client.get("/api/services")
    assert len(res_final.json()) == initial_count
    print("[PASS] CRUD completo (/api/services: GET, POST, PUT, DELETE) verificado con exito")


if __name__ == "__main__":
    print("=" * 65)
    print("EJECUTANDO SUITE DE PRUEBAS UNITARIAS DEL BACKEND (COSTO $0.00)")
    print("=" * 65)
    test_health_endpoint()
    test_pipelines_endpoint()
    test_crud_services()
    print("=" * 65)
    print("TODAS LAS PRUEBAS DEL BACKEND PASARON EXITOSAMENTE")
    print("=" * 65)

