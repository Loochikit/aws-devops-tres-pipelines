# 🏗️ Infraestructura como Código con Terraform (Pipeline 1)

Este directorio contiene la definición declarativa en **HashiCorp Terraform** para aprovisionar toda la infraestructura requerida en **Amazon Web Services (`us-east-2` - Ohio)**.

## 📦 Recursos Aprovisionados

1. **Red y Subredes (`data.aws_vpc.default` y `data.aws_subnets.default`):**
   - Reutiliza la VPC por defecto (`172.31.0.0/16`) y sus 3 subredes públicas (`us-east-2a`, `us-east-2b`, `us-east-2c`) para evitar bloqueos por límites de cuota en cuentas educativas.
2. **Grupos de Seguridad (`aws_security_group`):**
   - `devops-final-frontend-sg`: Permite tráfico entrante HTTP en el puerto `80` desde `0.0.0.0/0`.
   - `devops-final-backend-sg`: Permite tráfico entrante TCP en el puerto `8000` desde el Frontend y para validación de healthchecks del Pipeline 3.
3. **Registro Privado de Contenedores (`aws_ecr_repository`):**
   - `devops-final-backend`: Con escaneo de vulnerabilidades `scan_on_push = true`, política de ciclo de vida (máximo 5 imágenes) y `force_delete = true`.
   - `devops-final-frontend`: Con escaneo de vulnerabilidades `scan_on_push = true`, política de ciclo de vida (máximo 5 imágenes) y `force_delete = true`.
4. **Rol de Ejecución IAM (`data.aws_iam_role.ecs_task_execution_role`):**
   - Utiliza el rol preexistente `ecsTaskExecutionRole` (`arn:aws:iam::985882743176:role/ecsTaskExecutionRole`), evitando bloqueos de políticas SCP al no requerir `iam:CreateRole`.
5. **Observabilidad y Service Mesh (`aws_cloudwatch_log_group` y `aws_service_discovery_http_namespace`):**
   - Grupo de logs `/ecs/devops-final` con retención de 7 días.
   - Namespace `devops-final.local` de **ECS Service Connect** para que el contenedor Frontend (Nginx) resuelva internamente `http://backend:8000`.
6. **Clúster, Task Definitions y Servicios en Amazon ECS Fargate:**
   - Clúster `devops-final-cluster` con Container Insights habilitado.
   - Tareas Fargate dimensionadas al mínimo costo operativo: **`256 CPU` (0.25 vCPU) y `512 MB` RAM**.
   - Servicios `svc-backend` y `svc-frontend` con IP pública auto-asignada (`assign_public_ip = true`) y comunicación interna vía ECS Service Connect.

---

## 🚀 Instrucciones de Ejecución

### 1. Validación en Seco (Costo $0.00)
```bash
cd terraform
terraform init
terraform validate
terraform plan
```

### 2. Aprovisionamiento Real en AWS (Pipeline 1)
```bash
# Desde la raíz del proyecto usando el script automatizado:
python pipelines/pipeline1_infra.py --apply

# O manualmente desde la carpeta terraform/:
cd terraform
terraform apply -auto-approve
```

### 3. Destrucción Total de Infraestructura (Regreso a $0.00/hora)
```bash
# Desde la raíz del proyecto usando el script de limpieza:
python pipelines/destroy_infra.py

# O manualmente desde la carpeta terraform/:
cd terraform
terraform destroy -auto-approve
```

