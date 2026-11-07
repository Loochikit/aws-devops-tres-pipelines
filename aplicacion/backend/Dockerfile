# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Archivo: aplicacion/backend/Dockerfile
# Descripción: Imagen Docker optimizada para API REST FastAPI (Python 3.12 Slim)
# ==============================================================================

FROM python:3.12-slim

# Evitar archivos .pyc y habilitar logs en tiempo real hacia CloudWatch
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    AWS_REGION=us-east-2 \
    ENVIRONMENT=prod

WORKDIR /app

# Instalar dependencias primero para aprovechar el caché de capas de Docker
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiar el código fuente del backend
COPY app.py .

# Crear usuario sin privilegios (buena práctica DevSecOps)
RUN adduser --disabled-password --gecos "" appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# Healthcheck nativo del contenedor usando la librería estándar de Python
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]

