# ☁️ Proyecto Final: Tres Pipelines DevOps en AWS (ECS Fargate + ECR + Terraform)

<p align="center">
  <img src="https://img.shields.io/badge/Terraform-1.17_IaC-7B42BC?style=for-the-badge&logo=terraform&logoColor=white" alt="Terraform IaC" />
  <img src="https://img.shields.io/badge/Amazon_ECR-Container_Registry-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white" alt="Amazon ECR" />
  <img src="https://img.shields.io/badge/Amazon_ECS-AWS_Fargate-FF9900?style=for-the-badge&logo=amazon-ecs&logoColor=white" alt="Amazon ECS Fargate" />
  <img src="https://img.shields.io/badge/Docker-Containers-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/FastAPI-Python_3.12-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Nginx-Reverse_Proxy-009639?style=for-the-badge&logo=nginx&logoColor=white" alt="Nginx" />
  <img src="https://img.shields.io/badge/GitHub_Actions-CI%2FCD-2088FF?style=for-the-badge&logo=github-actions&logoColor=white" alt="GitHub Actions" />
</p>

<p align="center">
  <b>Universidad Tecnológica de Panamá (UTP)</b><br>
  <b>Facultad de Ingeniería de Sistemas Computacionales (FISC)</b><br>
  <i>Licenciatura en Desarrollo de Software · Asignatura: Tópicos Especiales 1 (Desarrollo en la Nube)</i><br>
  <b>Facilitador:</b> Prof. José Grimaldo | <b>Grupo:</b> 1SF241 | <b>Región AWS:</b> Ohio (<code>us-east-2</code>)
</p>

---

## 🎯 1. Objetivo y Descripción Ejecutiva

Este repositorio contiene la solución integral de ingeniería **Cloud & DevOps** para automatizar el ciclo de vida completo de una aplicación web Full-Stack contenedorizada en **Amazon Web Services (`us-east-2`)**, estructurada en **Tres Pipelines DevOps independientes y encadenados**:

1. **Pipeline 1 — Infraestructura como Código (Terraform):** Aprovisiona de forma declarativa la red (reutilizando la VPC por defecto y sus 3 subredes públicas), los Security Groups de mínimo privilegio, los 2 repositorios privados en **Amazon ECR**, el namespace de **AWS Cloud Map (ECS Service Connect)**, el grupo de logs en **Amazon CloudWatch** y el clúster serverless de **Amazon ECS con AWS Fargate** (`256 CPU / 512 MB RAM`).
2. **Pipeline 2 — Construcción y Publicación CI (Docker → Amazon ECR):** Ejecuta pruebas unitarias automatizadas sobre el Backend, construye las imágenes Docker optimizadas del `frontend` (Nginx 1.27 Alpine + Reverse Proxy) y del `backend` (FastAPI Python 3.12 Slim), las etiqueta con versión inmutable (`:<git-sha>`) y `:latest`, y las publica en **Amazon ECR** con escaneo automático de vulnerabilidades (`scan_on_push`).
3. **Pipeline 3 — Despliegue Continuo CD (Amazon ECS Fargate):** Fuerza una actualización sin tiempo de inactividad (*Rolling Update* con `--force-new-deployment`) sobre los servicios `svc-backend` y `svc-frontend` en **Amazon ECS**, descubre dinámicamente las direcciones IPv4 públicas asignadas a las interfaces de red (ENI) de las tareas Fargate y valida extremo a extremo los **Healthchecks HTTP** (`/api/health` y `/`).

---

## 🏛️ 2. Diagrama de Arquitectura y Flujo DevOps

```mermaid
flowchart TB
    subgraph CI_CD["🔄 Automatización DevOps (GitHub Actions & Scripts Locales)"]
        direction LR
        P1["🏗️ Pipeline 1: IaC<br/>Terraform 1.17<br/>(init, validate, plan, apply)"]
        P2["🐳 Pipeline 2: CI<br/>Docker Build & Push<br/>(:latest + :git-sha)"]
        P3["🚀 Pipeline 3: CD<br/>ECS Rolling Update<br/>& HTTP Healthchecks"]
        P1 -->|"1. Crea ECR y ECS"| P2
        P2 -->|"2. Publica Imágenes"| P3
    end

    subgraph AWS["☁️ AWS Cloud — Región Ohio (us-east-2) · Cuenta 985882743176"]
        subgraph ECR["Registro Privado Amazon ECR"]
            ECR_FE[("📦 devops-final-frontend<br/>(Nginx + UI)")]
            ECR_BE[("📦 devops-final-backend<br/>(FastAPI Python 3.12)")]
        end

        subgraph VPC["Default VPC (172.31.0.0/16) — Subredes Públicas Multi-AZ (2a, 2b, 2c)"]
            subgraph ECS["Clúster Amazon ECS Fargate (devops-final-cluster)"]
                FE["🌐 Servicio: svc-frontend<br/>Fargate (256 CPU / 512 MB)<br/>Nginx Reverse Proxy (Puerto 80)<br/>SG: devops-final-frontend-sg"]
                BE["⚙️ Servicio: svc-backend<br/>Fargate (256 CPU / 512 MB)<br/>FastAPI REST API (Puerto 8000)<br/>SG: devops-final-backend-sg"]
                FE <-->|"ECS Service Connect<br/>http://backend:8000/api/*"| BE
            end
        end

        CW[("📊 Amazon CloudWatch Logs<br/>/ecs/devops-final")]
        FE -.->|"awslogs"| CW
        BE -.->|"awslogs"| CW
    end

    P2 ==>|"docker push"| ECR_FE
    P2 ==>|"docker push"| ECR_BE
    ECR_FE ==>|"Pull Image"| FE
    ECR_BE ==>|"Pull Image"| BE
    P3 ==>|"update-service & verify"| ECS

    User(["👤 Usuario / Evaluador"]) ==>|"HTTP Puerto 80"| FE
```

---

## 📂 3. Estructura Modular del Proyecto (Cumplimiento de Rúbrica)

```text
aws-devops-tres-pipelines/
│
├── terraform/                              # [25 pts] INFRAESTRUCTURA COMO CÓDIGO (Pipeline 1)
│   ├── main.tf                             # VPC Default, SGs, ECR, Cloud Map, CloudWatch y ECS Fargate
│   ├── variables.tf                        # Variables parametrizadas (región, CPU/RAM, rol IAM, puertos)
│   ├── outputs.tf                          # Outputs de URIs de ECR, Clúster ECS, Servicios y Subredes
│   ├── terraform.tfvars.example            # Plantilla de variables de ejemplo sin secretos
│   └── README.md                           # Guía detallada de comandos de Terraform
│
├── aplicacion/                             # [20 pts] APLICACIÓN WEB FULL-STACK CONTENEDORIZADA
│   ├── backend/                            # API REST en Python 3.12 (FastAPI)
│   │   ├── app.py                          # Endpoints /api/health, /api/pipelines y CRUD /api/services
│   │   ├── requirements.txt                # Dependencias ligeras (fastapi, uvicorn, pydantic, httpx)
│   │   ├── test_backend.py                 # Suite de pruebas unitarias locales del Backend
│   │   ├── Dockerfile                      # Imagen python:3.12-slim con usuario no-root y HEALTHCHECK
│   │   └── .dockerignore
│   ├── frontend/                           # Interfaz Web Moderna + Reverse Proxy Nginx
│   │   ├── index.html                      # Dashboard "AWS DevOps Command Center"
│   │   ├── styles.css                      # Diseño Dark Mode + Glassmorphism responsive
│   │   ├── app.js                          # Cliente JS en tiempo real (GET, POST, PUT, DELETE)
│   │   ├── default.conf.template           # Plantilla Nginx con proxy_pass dinámico hacia Backend
│   │   ├── Dockerfile                      # Imagen nginx:1.27-alpine con HEALTHCHECK
│   │   └── .dockerignore
│   └── docker-compose.yml                  # Orquestación local ($0.00) para probar Frontend + Backend
│
├── pipelines/                              # [40 pts] DEFINICIONES Y SCRIPTS DE LOS 3 PIPELINES
│   ├── pipeline1_infra.py                  # Ejecutor Pipeline 1 (init, validate, plan y --apply)
│   ├── pipeline2_build_ecr.py              # Ejecutor Pipeline 2 (tests, docker build, tag y push ECR)
│   ├── pipeline3_deploy_ecs.py             # Ejecutor Pipeline 3 (ECS rolling update + healthcheck HTTP)
│   ├── destroy_infra.py                    # Script FinOps de apagado total (terraform destroy -> $0.00/h)
│   ├── destroy-infra.ps1                   # Atajo PowerShell para apagar infraestructura al instante
│   └── README.md                           # Documentación técnica y dependencias de los pipelines
│
├── .github/workflows/                      # WORKFLOWS CI/CD PARA GITHUB ACTIONS
│   ├── pipeline-1-infra.yml                # GitHub Actions: Pipeline 1 (Terraform IaC)
│   ├── pipeline-2-build-ecr.yml            # GitHub Actions: Pipeline 2 (Build & Push a ECR)
│   └── pipeline-3-deploy-ecs.yml           # GitHub Actions: Pipeline 3 (Deploy a ECS Fargate)
│
├── .gitignore                              # [15 pts] Protección estricta contra fugas de secretos y .tfstate
└── README.md                               # Documentación principal, arquitectura y guía de demostración
```

---

## 🛡️ 4. Decisiones de Arquitectura, Credenciales y Control de Costos (FinOps)

1. **Compatibilidad con Cuentas Educativas (SCP Safe):**
   - Se verificó mediante `aws iam list-roles` la existencia del rol **`ecsTaskExecutionRole`** (`arn:aws:iam::985882743176:role/ecsTaskExecutionRole`) con la política oficial `AmazonECSTaskExecutionRolePolicy`. Terraform lo referencia mediante un bloque `data "aws_iam_role"`, evitando errores de `AccessDenied` al no intentar crear roles IAM nuevos.
   - Se reutiliza la **VPC por defecto** (`vpc-0e0cb5d7215700c6f`) y sus 3 subredes públicas (`us-east-2a`, `us-east-2b`, `us-east-2c`), evitando límites de cuota de VPC e Internet Gateways.
2. **Comunicación Interna sin Costo de NAT Gateway ni ALB:**
   - El servicio `svc-frontend` (Nginx) se comunica internamente con `svc-backend` (FastAPI) a través de **Amazon ECS Service Connect** (`http://backend:8000/api/*`).
   - Cada tarea recibe una IP pública efímera (`assign_public_ip = true`) y recursos mínimos de **AWS Fargate (`256 CPU / 512 MB RAM`)**, logrando que el despliegue completo tarde menos de 60 segundos y cueste fracciones de centavo durante la demostración.
3. **Cero Secretos en el Repositorio:**
   - Las credenciales nunca se escriben en el código: localmente se leen del perfil configurado en `~/.aws/credentials`, y en GitHub Actions se inyectan mediante `secrets.AWS_ACCESS_KEY_ID` y `secrets.AWS_SECRET_ACCESS_KEY`.

---

## 💻 5. Guía de Prueba Local a Costo $0.00 (Sin Gastar Créditos de AWS)

Antes de encender recursos en la nube, puedes validar toda la solución localmente en tu PC:

### Paso A: Probar las Pruebas Unitarias del Backend y el Pipeline 1 en Seco ($0.00)
```bash
# 1. Ejecutar pruebas unitarias del Backend (GET /api/health, GET /api/pipelines, CRUD /api/services)
py aplicacion/backend/test_backend.py

# 2. Validar Terraform en seco contra AWS (init + validate + plan sin crear recursos)
py pipelines/pipeline1_infra.py
```

### Paso B: Levantar Frontend + Backend Localmente con Docker Compose ($0.00)
```bash
cd aplicacion
docker compose up -d --build
```
- **Interfaz Web (Frontend + Reverse Proxy Nginx):** [http://localhost:8085](http://localhost:8085)
- **API REST Backend Directa (Healthcheck):** [http://localhost:8000/api/health](http://localhost:8000/api/health)
- **Documentación Interactiva Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)

Para validar la comunicación local de forma automatizada:
```bash
py pipelines/test_local_e2e.py
```

Para detener los contenedores locales:
```bash
docker compose down
```

---

## 💻 6. Presentación en Vivo desde Otra Computadora (Paso a Paso)

Si vas a presentar la solución desde una laptop diferente, sigue estos pasos para reproducir o desplegar todo en menos de 3 minutos:

### 1. Clonar el Repositorio
```bash
git clone https://github.com/Loochikit/aws-devops-tres-pipelines.git
cd aws-devops-tres-pipelines
```

### 2. Configuración Rápida de AWS CLI
Asegúrate de que la máquina tenga instalado **AWS CLI v2** y configura las credenciales de la cuenta de laboratorio:
```bash
aws configure
```
* **AWS Access Key ID:** `[Tu Access Key ID de AWS]`
* **AWS Secret Access Key:** `[Tu Secret Access Key de AWS]`
* **Default region name:** `us-east-2` *(Obligatorio: Región Ohio)*
* **Default output format:** `json`

Valida la conexión instantáneamente:
```bash
aws sts get-caller-identity
```

### 3. Acceso a la Consola de AWS sin Contraseña (Portable STS Session)
Para abrir la consola web de AWS (Amazon ECS, Amazon ECR y CloudWatch Logs) en el navegador de la otra laptop sin tener que pedir contraseñas IAM ni usuario Root:
* **Opción USB / WhatsApp / Correo:** Genera previamente el archivo [`abrir_consola_aws.html`](generate_console_url.py) ejecutando `py generate_console_url.py` en tu PC principal, y transfiere el archivo `.html`. Al hacer doble clic en él en cualquier navegador, iniciará sesión automáticamente mediante **AWS STS Federation** con validez de 12 horas.
* **Opción Directa en la Otra Laptop:** Si la laptop ya tiene configurado `aws configure`, simplemente ejecuta:
  ```bash
  py generate_console_url.py
  start abrir_consola_aws.html
  ```

### 4. Ejecución de la Demostración en la Otra Laptop

#### Opción A: Demostración 100% Local ($0.00 / Sin Nube)
Si no deseas gastar créditos de laboratorio durante los ensayos previos:
```bash
# Levantar stack completo con Docker Compose:
cd aplicacion && docker compose up -d && cd ..
py pipelines/test_local_e2e.py
# Abrir en navegador: http://localhost:8085
```

#### Opción B: Demostración Real en AWS (Los Tres Pipelines)
Para la presentación oficial ante el facilitador:
```bash
# Paso 1: Aprovisionar infraestructura IaC con Terraform (~25 seg)
py pipelines/pipeline1_infra.py --apply

# Paso 2: Compilar y subir imágenes a Amazon ECR (~40 seg)
py pipelines/pipeline2_build_ecr.py

# Paso 3: Desplegar en ECS Fargate y verificar Healthchecks (~45 seg)
py pipelines/pipeline3_deploy_ecs.py
```
> [!TIP]
> `pipeline3_deploy_ecs.py` imprimirá en pantalla las URLs públicas listas y limpias para copiar:
> - `👉 APLICACIÓN WEB (FRONTEND): http://<IP_PUBLICA_FRONTEND>`
> - `👉 SWAGGER UI DOCS (BACKEND): http://<IP_PUBLICA_BACKEND>:8000/docs`
> - `👉 API HEALTHCHECK:           http://<IP_PUBLICA_BACKEND>:8000/api/health`
> Y las guardará automáticamente en el archivo `urls_despliegue.txt`.

---

## 🚀 7. Guía Paso a Paso para el Día de la Demo en Vivo en AWS

> [!IMPORTANT]
> **Dependencia entre Pipelines:**
> - Los pasos de publicación (`docker push`) del **Pipeline 2** requieren que primero se haya ejecutado el **Pipeline 1 (`--apply`)**, ya que el Pipeline 1 crea los repositorios `devops-final-backend` y `devops-final-frontend` en Amazon ECR.
> - El **Pipeline 3** requiere que el **Pipeline 1** haya creado el clúster ECS y que el **Pipeline 2** haya subido las imágenes `:latest` a Amazon ECR.

### Paso 1: Abrir la Consola Web de AWS (STS Federation)
```bash
py generate_console_url.py
```
Abre el archivo generado `abrir_consola_aws.html` y haz clic en los botones para tener abiertas las pestañas de **Amazon ECS**, **Amazon ECR** y **CloudWatch Logs** en Ohio (`us-east-2`).

### Paso 2: Ejecutar el Pipeline 1 (Aprovisionar Infraestructura con Terraform)
```bash
py pipelines/pipeline1_infra.py --apply
```
*Tiempo estimado: ~25 segundos. Crea los 14 recursos en AWS (Security Groups, repositorios ECR, CloudWatch, Cloud Map, Clúster ECS, Task Definitions y Servicios Fargate).*

### Paso 3: Ejecutar el Pipeline 2 (Construir Imágenes Docker y Publicar en ECR)
```bash
py pipelines/pipeline2_build_ecr.py
```
*Tiempo estimado: ~45 segundos. Ejecuta tests unitarios, construye las imágenes de Frontend y Backend, las etiqueta con `:latest` y `:<git-sha>`, inicia sesión en ECR y hace `docker push`.*

### Paso 4: Ejecutar el Pipeline 3 (Desplegar en ECS Fargate y Verificar Healthchecks)
```bash
py pipelines/pipeline3_deploy_ecs.py
```
*Tiempo estimado: ~45 segundos. Fuerza el despliegue en `svc-backend` y `svc-frontend`, espera a que las tareas estén en estado `RUNNING`, obtiene automáticamente las IPs públicas de AWS Fargate, verifica los healthchecks HTTP y muestra en pantalla la URL pública lista para abrir en el navegador.*

---

## 🧹 8. Apagado Instantáneo al Terminar la Demo (`destroy-infra` → $0.00/hora)

Apenas termines tus capturas o la demostración en vivo frente al profesor, ejecuta **un solo comando** para eliminar todos los servicios ECS, imágenes ECR y recursos de red, regresando inmediatamente a **$0.00/hora**:

```bash
py pipelines/destroy_infra.py
```
*(O en PowerShell: `.\pipelines\destroy-infra.ps1`)*

---

## 👥 9. Integrantes del Equipo (Grupo 1SF241)

| Integrante | Cédula / Identificación |
| :--- | :--- |
| **Diego Gordón** | `8-1017-349` |
| **Manuel Campos** | `8-1022-1118` |
| **Fernando Jimenez** | `20-24-7669` |
| **Bryan Law** | `8-104-2459` |
| **Alexis Miranda** | `9-765-1202` |

