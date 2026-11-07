# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Archivo: terraform/variables.tf
# Descripción: Parámetros configurables de la infraestructura en AWS (Ohio)
# ==============================================================================

variable "aws_region" {
  description = "Región de AWS donde se aprovisionará la infraestructura (Ohio)"
  type        = string
  default     = "us-east-2"
}

variable "project_name" {
  description = "Prefijo identificador para todos los recursos del proyecto DevOps"
  type        = string
  default     = "devops-final"
}

variable "environment" {
  description = "Entorno de despliegue (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "ecs_execution_role_name" {
  description = "Nombre del rol IAM preexistente en la cuenta para ejecución de tareas ECS Fargate (evita bloqueos SCP)"
  type        = string
  default     = "ecsTaskExecutionRole"
}

variable "fargate_cpu" {
  description = "Unidades de CPU para las tareas de AWS Fargate (256 = 0.25 vCPU, mínimo costo)"
  type        = string
  default     = "256"
}

variable "fargate_memory" {
  description = "Memoria RAM en MiB para las tareas de AWS Fargate (512 = 0.5 GB, mínimo costo)"
  type        = string
  default     = "512"
}

variable "frontend_port" {
  description = "Puerto HTTP expuesto por el contenedor Frontend (Nginx)"
  type        = number
  default     = 80
}

variable "backend_port" {
  description = "Puerto TCP expuesto por el contenedor Backend (FastAPI REST API)"
  type        = number
  default     = 8000
}

variable "desired_count" {
  description = "Número deseado de tareas en ejecución por cada servicio en ECS"
  type        = number
  default     = 1
}

variable "image_tag" {
  description = "Etiqueta de la imagen Docker a desplegar desde Amazon ECR"
  type        = string
  default     = "latest"
}

