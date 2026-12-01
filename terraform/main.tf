# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Archivo: terraform/main.tf
# Descripción: Aprovisionamiento IaC completo (Red, SG, ECR, CloudWatch, ECS Fargate)
# Región: us-east-2 (Ohio)
# ==============================================================================

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform-Pipeline-1"
      University  = "UTP-FISC"
    }
  }
}

# ------------------------------------------------------------------------------
# 1. DATA SOURCES: Identidad, VPC por Defecto, Subredes y Rol IAM Preexistente
# ------------------------------------------------------------------------------

data "aws_caller_identity" "current" {}

# Reutilización de la VPC por defecto para evitar límites de cuota en cuentas educativas
data "aws_vpc" "default" {
  default = true
}

# Descubrimiento automático de las subredes públicas de la VPC por defecto
data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

# Reutilización del rol IAM preexistente (ecsTaskExecutionRole) verificado en la cuenta
# Esto previene errores de permisos por políticas SCP en laboratorios educativos
data "aws_iam_role" "ecs_task_execution_role" {
  name = var.ecs_execution_role_name
}

# ------------------------------------------------------------------------------
# 2. SEGURIDAD DE RED: Security Groups (Mínimo Privilegio con ALB)
# ------------------------------------------------------------------------------

resource "aws_security_group" "alb_sg" {
  name        = "${var.project_name}-alb-sg"
  description = "Permite trafico HTTP publico en el puerto 80 hacia el Application Load Balancer"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "HTTP publico desde Internet hacia el ALB"
    from_port   = var.frontend_port
    to_port     = var.frontend_port
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "Salida hacia las tareas del Frontend en ECS Fargate"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-alb-sg"
  }
}

resource "aws_security_group" "frontend_sg" {
  name        = "${var.project_name}-frontend-sg"
  description = "Permite trafico HTTP en el puerto 80 unicamente desde el ALB hacia el Frontend Nginx"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description     = "HTTP entrante exclusivamente desde el Security Group del ALB"
    from_port       = var.frontend_port
    to_port         = var.frontend_port
    protocol        = "tcp"
    security_groups = [aws_security_group.alb_sg.id]
  }

  egress {
    description = "Salida hacia ECR, CloudWatch y Backend interno"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-frontend-sg"
  }
}

resource "aws_security_group" "backend_sg" {
  name        = "${var.project_name}-backend-sg"
  description = "Permite trafico hacia la API REST del Backend unicamente desde el Frontend (Service Connect)"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description     = "Trafico interno desde el Security Group del Frontend (Service Connect)"
    from_port       = var.backend_port
    to_port         = var.backend_port
    protocol        = "tcp"
    security_groups = [aws_security_group.frontend_sg.id]
  }

  egress {
    description = "Salida hacia ECR y CloudWatch Logs"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-backend-sg"
  }
}

# ------------------------------------------------------------------------------
# 2.5 BALANCEADOR DE CARGA: Application Load Balancer (URL Pública Fija)
# ------------------------------------------------------------------------------

resource "aws_lb" "main" {
  name                       = "${var.project_name}-alb"
  internal                   = false
  load_balancer_type         = "application"
  security_groups            = [aws_security_group.alb_sg.id]
  subnets                    = data.aws_subnets.default.ids
  enable_deletion_protection = false

  tags = {
    Name = "${var.project_name}-alb"
  }
}

resource "aws_lb_target_group" "frontend" {
  name                 = "${var.project_name}-fe-tg"
  port                 = var.frontend_port
  protocol             = "HTTP"
  vpc_id               = data.aws_vpc.default.id
  target_type          = "ip"
  deregistration_delay = 15

  health_check {
    enabled             = true
    path                = "/"
    protocol            = "HTTP"
    matcher             = "200"
    interval            = 15
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 3
  }

  tags = {
    Name = "${var.project_name}-fe-tg"
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = var.frontend_port
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.frontend.arn
  }
}

# ------------------------------------------------------------------------------
# 3. REGISTRO DE CONTENEDORES: Amazon ECR (Frontend y Backend)
# ------------------------------------------------------------------------------

resource "aws_ecr_repository" "backend" {
  name                 = "${var.project_name}-backend"
  image_tag_mutability = "MUTABLE"
  force_delete         = true # Permite destruir el repositorio aunque contenga imagenes (FinOps)

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name      = "${var.project_name}-backend"
    Component = "backend"
  }
}

resource "aws_ecr_repository" "frontend" {
  name                 = "${var.project_name}-frontend"
  image_tag_mutability = "MUTABLE"
  force_delete         = true # Permite destruir el repositorio aunque contenga imagenes (FinOps)

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name      = "${var.project_name}-frontend"
    Component = "frontend"
  }
}

# Política de ciclo de vida para mantener máximo 5 imágenes y evitar cobros de almacenamiento
resource "aws_ecr_lifecycle_policy" "backend_policy" {
  repository = aws_ecr_repository.backend.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Mantener solo las ultimas 5 imagenes construidas por el Pipeline 2"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 5
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

resource "aws_ecr_lifecycle_policy" "frontend_policy" {
  repository = aws_ecr_repository.frontend.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Mantener solo las ultimas 5 imagenes construidas por el Pipeline 2"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 5
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

# ------------------------------------------------------------------------------
# 4. OBSERVABILIDAD Y DESCUBRIMIENTO: CloudWatch Logs & Cloud Map Namespace
# ------------------------------------------------------------------------------

resource "aws_cloudwatch_log_group" "ecs_logs" {
  name              = "/ecs/${var.project_name}"
  retention_in_days = 7

  tags = {
    Name = "${var.project_name}-logs"
  }
}

# Espacio de nombres HTTP para que el Frontend (Nginx) descubra al Backend como http://backend:8000
resource "aws_service_discovery_http_namespace" "service_connect" {
  name        = "${var.project_name}.local"
  description = "Namespace de ECS Service Connect para comunicacion interna Frontend -> Backend"
}

# ------------------------------------------------------------------------------
# 5. ORQUESTACIÓN DE CONTENEDORES: Clúster de Amazon ECS (Fargate)
# ------------------------------------------------------------------------------

resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-cluster"

  service_connect_defaults {
    namespace = aws_service_discovery_http_namespace.service_connect.arn
  }

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = {
    Name = "${var.project_name}-cluster"
  }
}

resource "aws_ecs_cluster_capacity_providers" "main" {
  cluster_name       = aws_ecs_cluster.main.name
  capacity_providers = ["FARGATE", "FARGATE_SPOT"]

  default_capacity_provider_strategy {
    base              = 1
    weight            = 100
    capacity_provider = "FARGATE"
  }
}

# ------------------------------------------------------------------------------
# 6. DEFINICIONES DE TAREAS (Task Definitions - 256 CPU / 512 MB Memory)
# ------------------------------------------------------------------------------

resource "aws_ecs_task_definition" "backend" {
  family                   = "${var.project_name}-backend-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.fargate_cpu
  memory                   = var.fargate_memory
  execution_role_arn       = data.aws_iam_role.ecs_task_execution_role.arn
  task_role_arn            = data.aws_iam_role.ecs_task_execution_role.arn

  container_definitions = jsonencode([
    {
      name      = "backend"
      image     = "${aws_ecr_repository.backend.repository_url}:${var.image_tag}"
      essential = true
      portMappings = [
        {
          name          = "backend-port"
          containerPort = var.backend_port
          hostPort      = var.backend_port
          protocol      = "tcp"
          appProtocol   = "http"
        }
      ]
      environment = [
        {
          name  = "PORT"
          value = tostring(var.backend_port)
        },
        {
          name  = "AWS_REGION"
          value = var.aws_region
        },
        {
          name  = "ENVIRONMENT"
          value = var.environment
        },
        {
          name  = "ORCHESTRATOR"
          value = "Amazon ECS Fargate (us-east-2)"
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.ecs_logs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "backend"
        }
      }
    }
  ])

  tags = {
    Name      = "${var.project_name}-backend-task"
    Component = "backend"
  }
}

resource "aws_ecs_task_definition" "frontend" {
  family                   = "${var.project_name}-frontend-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.fargate_cpu
  memory                   = var.fargate_memory
  execution_role_arn       = data.aws_iam_role.ecs_task_execution_role.arn
  task_role_arn            = data.aws_iam_role.ecs_task_execution_role.arn

  container_definitions = jsonencode([
    {
      name      = "frontend"
      image     = "${aws_ecr_repository.frontend.repository_url}:${var.image_tag}"
      essential = true
      portMappings = [
        {
          name          = "frontend-port"
          containerPort = var.frontend_port
          hostPort      = var.frontend_port
          protocol      = "tcp"
          appProtocol   = "http"
        }
      ]
      environment = [
        {
          name  = "BACKEND_HOST"
          value = "backend"
        },
        {
          name  = "BACKEND_PORT"
          value = tostring(var.backend_port)
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.ecs_logs.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "frontend"
        }
      }
    }
  ])

  tags = {
    Name      = "${var.project_name}-frontend-task"
    Component = "frontend"
  }
}

# ------------------------------------------------------------------------------
# 7. SERVICIOS ECS FARGATE (Con ECS Service Connect e IP Pública Auto-asignada)
# ------------------------------------------------------------------------------

resource "aws_ecs_service" "backend" {
  name            = "svc-backend"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.backend.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  # Permite reinicio limpio durante despliegues continuos del Pipeline 3
  deployment_minimum_healthy_percent = 50
  deployment_maximum_percent         = 200

  network_configuration {
    subnets          = data.aws_subnets.default.ids
    security_groups  = [aws_security_group.backend_sg.id]
    assign_public_ip = true
  }

  # Publica el endpoint http://backend:8000 dentro del namespace Service Connect
  service_connect_configuration {
    enabled   = true
    namespace = aws_service_discovery_http_namespace.service_connect.arn

    service {
      port_name      = "backend-port"
      discovery_name = "backend"

      client_alias {
        port     = var.backend_port
        dns_name = "backend"
      }
    }
  }

  tags = {
    Name      = "${var.project_name}-svc-backend"
    Component = "backend"
  }
}

resource "aws_ecs_service" "frontend" {
  name                              = "svc-frontend"
  cluster                           = aws_ecs_cluster.main.id
  task_definition                   = aws_ecs_task_definition.frontend.arn
  desired_count                     = var.desired_count
  launch_type                       = "FARGATE"
  health_check_grace_period_seconds = 30

  # Zero-downtime rolling update: levanta y valida la tarea nueva en el ALB antes de drenar la vieja
  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200

  network_configuration {
    subnets          = data.aws_subnets.default.ids
    security_groups  = [aws_security_group.frontend_sg.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.frontend.arn
    container_name   = "frontend"
    container_port   = var.frontend_port
  }

  # Se conecta como cliente al namespace Service Connect para resolver http://backend:8000
  service_connect_configuration {
    enabled   = true
    namespace = aws_service_discovery_http_namespace.service_connect.arn
  }

  depends_on = [aws_ecs_service.backend, aws_lb_listener.http]

  tags = {
    Name      = "${var.project_name}-svc-frontend"
    Component = "frontend"
  }
}

