"""
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Archivo: aplicacion/backend/app.py
Descripción: API REST en FastAPI para monitoreo DevOps y gestión CRUD de microservicios
             ejecutada en contenedores Docker sobre Amazon ECS Fargate (us-east-2).
"""

import os
import socket
import platform
import time
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

START_TIME = time.time()
REQUEST_COUNTER = 0

app = FastAPI(
    title="AWS DevOps Three-Pipelines API",
    description=(
        "API REST Backend para el Proyecto Final 'Tres Pipelines DevOps en AWS' (UTP - FISC). "
        "Provee telemetría en vivo del contenedor en ECS Fargate, estado de los 3 pipelines "
        "y operaciones CRUD completas."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Habilitar CORS para comunicación fluida con el Frontend (local y en AWS ECS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def count_requests(request: Request, call_next):
    global REQUEST_COUNTER
    REQUEST_COUNTER += 1
    response = await call_next(request)
    return response


# ==============================================================================
# MODELOS DE DATOS (Pydantic Schemas)
# ==============================================================================

class ServiceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, description="Nombre del microservicio o componente AWS")
    component_type: str = Field(default="ECS Fargate Service", description="Tipo de recurso o servicio")
    version_tag: str = Field(default="v1.0.0-latest", description="Tag de imagen en Amazon ECR")
    status: str = Field(default="OPERATIONAL", description="Estado: OPERATIONAL, DEPLOYING, DEGRADED")
    cpu_Memory: str = Field(default="256 CPU / 512 MB", description="Asignación de recursos en Fargate")
    owner: str = Field(default="DevOps Team 1SF241", description="Responsable del despliegue")


class ServiceUpdate(BaseModel):
    status: Optional[str] = None
    version_tag: Optional[str] = None
    cpu_Memory: Optional[str] = None


class ServiceItem(ServiceCreate):
    id: int
    created_at: str
    region: str


# ==============================================================================
# ALMACÉN EN MEMORIA CON DATOS SEMILLA (Seed Data de la Arquitectura AWS)
# ==============================================================================

AWS_REGION = os.getenv("AWS_REGION", "us-east-2")
ENVIRONMENT = os.getenv("ENVIRONMENT", "prod")
ORCHESTRATOR = os.getenv("ORCHESTRATOR", "Amazon ECS Fargate / Docker")

SERVICES_DB: List[dict] = [
    {
        "id": 1,
        "name": "svc-frontend (Nginx Reverse Proxy + UI)",
        "component_type": "ECS Fargate Task",
        "version_tag": "latest",
        "status": "OPERATIONAL",
        "cpu_Memory": "256 CPU / 512 MB",
        "owner": "Pipeline 2 & 3 (ECR -> ECS)",
        "region": AWS_REGION,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    },
    {
        "id": 2,
        "name": "svc-backend (FastAPI Python 3.12 REST)",
        "component_type": "ECS Fargate Task",
        "version_tag": "latest",
        "status": "OPERATIONAL",
        "cpu_Memory": "256 CPU / 512 MB",
        "owner": "Pipeline 2 & 3 (ECR -> ECS)",
        "region": AWS_REGION,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    },
    {
        "id": 3,
        "name": "devops-final-cluster (ECS Service Connect)",
        "component_type": "ECS Cluster & Cloud Map",
        "version_tag": "terraform-v1.17",
        "status": "OPERATIONAL",
        "cpu_Memory": "Serverless Fargate",
        "owner": "Pipeline 1 (Terraform IaC)",
        "region": AWS_REGION,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    },
    {
        "id": 4,
        "name": "Amazon ECR Repositories (Frontend & Backend)",
        "component_type": "Container Registry",
        "version_tag": "scan-on-push",
        "status": "OPERATIONAL",
        "cpu_Memory": "Lifecycle Max 5 Images",
        "owner": "Pipeline 1 & 2 (IaC + Build)",
        "region": AWS_REGION,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    },
]
NEXT_ID = 5


# ==============================================================================
# ENDPOINTS DE SALUD Y TELEMETRÍA (Healthchecks para Pipeline 3 y ECS)
# ==============================================================================

def _build_health_payload() -> dict:
    uptime_sec = round(time.time() - START_TIME, 2)
    return {
        "status": "healthy",
        "service": "devops-final-backend",
        "version": "1.0.0",
        "region": AWS_REGION,
        "environment": ENVIRONMENT,
        "orchestrator": ORCHESTRATOR,
        "container_hostname": socket.gethostname(),
        "python_version": platform.python_version(),
        "uptime_seconds": uptime_sec,
        "total_requests_served": REQUEST_COUNTER,
        "registered_services_count": len(SERVICES_DB),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health", tags=["Healthcheck"])
def root_health():
    """Healthcheck directo para balanceadores y pruebas rápidas."""
    return _build_health_payload()


@app.get("/api/health", tags=["Healthcheck"])
def api_health():
    """Endpoint principal de salud consumido por el Frontend y verificado por el Pipeline 3."""
    return _build_health_payload()


@app.get("/api/pipelines", tags=["DevOps Pipelines"])
def get_pipelines_info():
    """Devuelve el estado arquitectónico de los 3 Pipelines DevOps del proyecto final."""
    return {
        "project": "PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS",
        "region": AWS_REGION,
        "account_id": "985882743176",
        "pipelines": [
            {
                "id": "pipeline-1",
                "name": "Pipeline 1: Infraestructura como Código (Terraform)",
                "tools": ["Terraform 1.17", "AWS Provider ~> 5.0", "GitHub Actions"],
                "resources": [
                    "Default VPC & Public Subnets (us-east-2a/b/c)",
                    "Security Groups (Frontend Port 80, Backend Port 8000)",
                    "Amazon ECR (devops-final-frontend & devops-final-backend)",
                    "Amazon ECS Cluster (devops-final-cluster) + Service Connect",
                    "ECS Task Definitions (256 CPU / 512 MB) & Fargate Services",
                ],
                "status": "READY",
            },
            {
                "id": "pipeline-2",
                "name": "Pipeline 2: Construcción y Publicación CI (Docker -> ECR)",
                "tools": ["Docker Buildx", "Amazon ECR", "AWS CLI v2", "GitHub Actions"],
                "resources": [
                    "Autenticación segura mediante aws ecr get-login-password",
                    "Compilación multi-etiqueta (:latest y :<git-sha>)",
                    "Publicación de imágenes en Amazon ECR con escaneo automático",
                ],
                "status": "READY",
            },
            {
                "id": "pipeline-3",
                "name": "Pipeline 3: Despliegue Continuo CD (Amazon ECS Fargate)",
                "tools": ["Amazon ECS", "AWS Fargate", "HTTP Healthcheck Verifier"],
                "resources": [
                    "Actualización rolling update (--force-new-deployment)",
                    "Descubrimiento automático de IPs públicas asignadas a las tareas",
                    "Verificación E2E de /api/health y UI del Frontend",
                ],
                "status": "READY",
            },
        ],
    }


# ==============================================================================
# ENDPOINTS CRUD DE SERVICIOS / DESPLIEGUES (/api/services)
# ==============================================================================

@app.get("/api/services", response_model=List[ServiceItem], tags=["CRUD Microservicios"])
def list_services():
    """Obtiene el listado completo de microservicios y despliegues registrados."""
    return SERVICES_DB


@app.post("/api/services", response_model=ServiceItem, status_code=201, tags=["CRUD Microservicios"])
def create_service(payload: ServiceCreate):
    """Registra un nuevo microservicio o despliegue en el monitor DevOps."""
    global NEXT_ID
    new_item = {
        "id": NEXT_ID,
        "name": payload.name.strip(),
        "component_type": payload.component_type.strip(),
        "version_tag": payload.version_tag.strip(),
        "status": payload.status.strip().upper(),
        "cpu_Memory": payload.cpu_Memory.strip(),
        "owner": payload.owner.strip(),
        "region": AWS_REGION,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    NEXT_ID += 1
    SERVICES_DB.insert(0, new_item)
    return new_item


@app.put("/api/services/{service_id}", response_model=ServiceItem, tags=["CRUD Microservicios"])
def update_service(service_id: int, payload: ServiceUpdate):
    """Actualiza el estado, versión o recursos de un servicio existente."""
    for item in SERVICES_DB:
        if item["id"] == service_id:
            if payload.status is not None:
                item["status"] = payload.status.strip().upper()
            if payload.version_tag is not None:
                item["version_tag"] = payload.version_tag.strip()
            if payload.cpu_Memory is not None:
                item["cpu_Memory"] = payload.cpu_Memory.strip()
            return item
    raise HTTPException(status_code=404, detail=f"Servicio con ID {service_id} no encontrado")


@app.delete("/api/services/{service_id}", tags=["CRUD Microservicios"])
def delete_service(service_id: int):
    """Elimina un registro de servicio del monitor."""
    for idx, item in enumerate(SERVICES_DB):
        if item["id"] == service_id:
            removed = SERVICES_DB.pop(idx)
            return {"message": "Servicio eliminado correctamente", "deleted": removed}
    raise HTTPException(status_code=404, detail=f"Servicio con ID {service_id} no encontrado")


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)

