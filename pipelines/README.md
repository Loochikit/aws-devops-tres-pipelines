# 🔄 Automatización de los Tres Pipelines DevOps

Esta carpeta contiene los **scripts ejecutables locales** (en Python y PowerShell) que complementan los workflows declarativos de **GitHub Actions** ubicados en [`.github/workflows/`](../.github/workflows/).

Durante la demostración en vivo, puedes ejecutar los pipelines tanto desde la pestaña **Actions** de GitHub como directamente desde tu terminal local con salida detallada en tiempo real.

---

## 📋 Catálogo de Pipelines y Scripts

| Pipeline / Script | Archivo Local | Workflow GitHub Actions | Propósito Principal |
| :--- | :--- | :--- | :--- |
| **Pipeline 1 (IaC)** | `pipelines/pipeline1_infra.py` | `.github/workflows/pipeline-1-infra.yml` | Ejecuta `terraform init`, `terraform validate`, `terraform plan` y (con `--apply`) `terraform apply -auto-approve`. |
| **Pipeline 2 (CI & ECR)** | `pipelines/pipeline2_build_ecr.py` | `.github/workflows/pipeline-2-build-ecr.yml` | Ejecuta tests unitarios del Backend, compila imágenes Docker (`frontend` y `backend`), las etiqueta (`:latest` + `:<git-sha>`) y las publica en **Amazon ECR**. |
| **Pipeline 3 (CD & ECS)** | `pipelines/pipeline3_deploy_ecs.py` | `.github/workflows/pipeline-3-deploy-ecs.yml` | Actualiza los servicios en **Amazon ECS Fargate** (`--force-new-deployment`), descubre las IPs públicas asignadas y verifica los **Healthchecks HTTP** (`/api/health` y `/`). |
| **Apagado FinOps ($0.00/h)** | `pipelines/destroy_infra.py` / `destroy-infra.ps1` | `.github/workflows/pipeline-1-infra.yml` (`destroy`) | Destruye toda la infraestructura en AWS (`terraform destroy -auto-approve`) y confirma que no queden recursos cobrando por hora. |

---

## 🔗 Dependencias Estrictas entre los 3 Pipelines

```mermaid
flowchart LR
    P1["🏗️ Pipeline 1: Terraform IaC<br/>(Crea SG, ECR, Cloud Map, ECS Cluster & Services)"] --> P2["🐳 Pipeline 2: Build & Push ECR<br/>(Autentica en ECR y sube imágenes :latest + :sha)"]
    P2 --> P3["🚀 Pipeline 3: Deploy ECS Fargate<br/>(Rolling Update + Healthcheck HTTP E2E)"]
    P3 -.->|"Al terminar la demo"| D["🧹 destroy-infra<br/>(Terraform Destroy -> $0.00/h)"]
```

1. **¿Por qué el Pipeline 2 depende del Pipeline 1?**
   - El **Pipeline 2** ejecuta `aws ecr get-login-password` y `docker push` hacia los repositorios `devops-final-backend` y `devops-final-frontend`. Esos dos repositorios de Amazon ECR son creados por el **Pipeline 1** (`terraform apply`).
   - Sin embargo, puedes probar el Pipeline 2 localmente a **costo $0.00** antes de crear recursos en AWS ejecutando:
     ```bash
     python pipelines/pipeline2_build_ecr.py --local-only
     ```

2. **¿Por qué el Pipeline 3 depende de los Pipelines 1 y 2?**
   - El **Pipeline 3** ejecuta `aws ecs update-service --force-new-deployment` sobre el clúster `devops-final-cluster` (creado por el **Pipeline 1**) para que AWS Fargate descargue y ejecute las imágenes Docker publicadas en ECR por el **Pipeline 2**.

