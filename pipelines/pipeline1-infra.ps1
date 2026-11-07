# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Script PowerShell: pipelines/pipeline1-infra.ps1
# Uso:
#   Modo Seguro ($0.00):   .\pipelines\pipeline1-infra.ps1
#   Modo Despliegue Real:  .\pipelines\pipeline1-infra.ps1 -Apply
# ==============================================================================
param(
    [switch]$Apply
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($Apply) {
    py "$ScriptDir\pipeline1_infra.py" --apply
} else {
    py "$ScriptDir\pipeline1_infra.py"
}

