# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Archivo: aplicacion/frontend/Dockerfile
# Descripción: Imagen Docker ligera en Nginx Alpine con Reverse Proxy dinámico
# ==============================================================================

FROM nginx:1.27-alpine

# Variables de entorno por defecto (compatibles con Docker Compose y ECS Service Connect)
ENV BACKEND_HOST=backend \
    BACKEND_PORT=8000

# La imagen oficial de Nginx procesa /etc/nginx/templates/*.template con envsubst
COPY default.conf.template /etc/nginx/templates/default.conf.template

# Copiar los activos web del Frontend
COPY index.html /usr/share/nginx/html/index.html
COPY styles.css /usr/share/nginx/html/styles.css
COPY app.js /usr/share/nginx/html/app.js

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]

