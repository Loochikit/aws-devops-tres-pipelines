# ==============================================================================
# PROYECTO FINAL: TRES PIPELINES DEVOPS EN AWS
# Script PowerShell: pipelines/destroy-infra.ps1
# Descripción: Apagado rápido para eliminar toda la infraestructura en AWS y
#              volver a costo $0.00/hora.
# ==============================================================================

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
py "$ScriptDir\destroy_infra.py"
