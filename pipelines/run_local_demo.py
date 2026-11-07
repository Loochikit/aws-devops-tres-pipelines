"""
==============================================================================
PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
Script: pipelines/run_local_demo.py
Descripción: Levanta en un solo servidor local (puerto 8080) tanto el Frontend
             Web (HTML/CSS/JS) como la API REST del Backend (FastAPI) para
             pruebas instantáneas en localhost a costo $0.00 (como alternativa
             ultraligera o complemento a Docker Compose).
Uso:
  py pipelines/run_local_demo.py
==============================================================================
"""

import os
import sys
from pathlib import Path
import uvicorn
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "aplicacion" / "backend"
FRONTEND_DIR = ROOT_DIR / "aplicacion" / "frontend"

sys.path.insert(0, str(BACKEND_DIR))
from app import app  # noqa: E402

# Montar los archivos estáticos del Frontend en la raíz (/) después de las rutas /api/*
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

if __name__ == "__main__":
    port = int(os.getenv("LOCAL_PORT", "8085"))
    print("=" * 72)
    print("🚀 SERVIDOR LOCAL FULL-STACK ACTIVO (COSTO EN NUBE: $0.00)")
    print(f"🌐 Abre en tu navegador: http://localhost:{port}")
    print(f"⚙️  Healthcheck API:      http://localhost:{port}/api/health")
    print(f"📘 Swagger UI:           http://localhost:{port}/docs")
    print("=" * 72)
    uvicorn.run(app, host="0.0.0.0", port=port)

