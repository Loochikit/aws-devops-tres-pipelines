# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Script PowerShell: pipelines/pipeline2-build-ecr.ps1
# Uso:
#   Modo Local ($0.00):        .\pipelines\pipeline2-build-ecr.ps1 -LocalOnly
#   Modo Build & Push a ECR:   .\pipelines\pipeline2-build-ecr.ps1
# ==============================================================================
param(
    [switch]$LocalOnly
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($LocalOnly) {
    py "$ScriptDir\pipeline2_build_ecr.py" --local-only
} else {
    py "$ScriptDir\pipeline2_build_ecr.py"
}

