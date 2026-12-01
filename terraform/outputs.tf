# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Archivo: terraform/outputs.tf
# Descripción: Valores de salida para los Pipelines 2 (ECR) y 3 (ECS Deploy)
# ==============================================================================

output "aws_account_id" {
  description = "ID de la cuenta de AWS utilizada"
  value       = data.aws_caller_identity.current.account_id
}

output "aws_region" {
  description = "Región de AWS configurada"
  value       = var.aws_region
}

output "vpc_id" {
  description = "ID de la VPC por defecto reutilizada"
  value       = data.aws_vpc.default.id
}

output "subnet_ids" {
  description = "Lista de IDs de subredes públicas utilizadas en ECS Fargate"
  value       = data.aws_subnets.default.ids
}

output "ecr_backend_repository_url" {
  description = "URI del repositorio Amazon ECR para la imagen del Backend"
  value       = aws_ecr_repository.backend.repository_url
}

output "ecr_frontend_repository_url" {
  description = "URI del repositorio Amazon ECR para la imagen del Frontend"
  value       = aws_ecr_repository.frontend.repository_url
}

output "ecs_cluster_name" {
  description = "Nombre del clúster de Amazon ECS creado"
  value       = aws_ecs_cluster.main.name
}

output "ecs_backend_service_name" {
  description = "Nombre del servicio ECS para el Backend"
  value       = aws_ecs_service.backend.name
}

output "ecs_frontend_service_name" {
  description = "Nombre del servicio ECS para el Frontend"
  value       = aws_ecs_service.frontend.name
}

output "cloudwatch_log_group" {
  description = "Grupo de logs en Amazon CloudWatch para contenedores ECS"
  value       = aws_cloudwatch_log_group.ecs_logs.name
}

output "service_connect_namespace" {
  description = "Namespace de AWS Cloud Map / ECS Service Connect"
  value       = aws_service_discovery_http_namespace.service_connect.name
}

output "alb_dns_name" {
  description = "Nombre DNS público fijo del Application Load Balancer (no cambia entre despliegues)"
  value       = aws_lb.main.dns_name
}

output "alb_url" {
  description = "URL pública fija del Frontend (Aplicación Web)"
  value       = "http://${aws_lb.main.dns_name}"
}

output "swagger_url" {
  description = "URL pública fija de Swagger UI (enrutada al Backend vía Nginx + Service Connect)"
  value       = "http://${aws_lb.main.dns_name}/docs"
}

output "healthcheck_url" {
  description = "URL pública fija del Healthcheck JSON del Backend (vía ALB + Nginx + Service Connect)"
  value       = "http://${aws_lb.main.dns_name}/api/health"
}

