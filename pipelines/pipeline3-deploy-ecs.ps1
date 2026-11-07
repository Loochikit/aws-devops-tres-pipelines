# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Script PowerShell: pipelines/pipeline3-deploy-ecs.ps1
# Uso:
#   Modo Dry-Run ($0.00):     .\pipelines\pipeline3-deploy-ecs.ps1 -DryRun
#   Modo Despliegue Real ECS: .\pipelines\pipeline3-deploy-ecs.ps1
# ==============================================================================
param(
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($DryRun) {
    py "$ScriptDir\pipeline3_deploy_ecs.py" --dry-run
} else {
    py "$ScriptDir\pipeline3_deploy_ecs.py"
}

