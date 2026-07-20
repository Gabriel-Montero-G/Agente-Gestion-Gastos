$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

uv sync --group dev
npm --prefix frontend install
$env:PYTHONPATH = (Resolve-Path "backend/src").Path
uv run python scripts/export_openapi.py
npm --prefix frontend run types:api
npm --prefix frontend run build

Write-Host "Instalación completa. Ejecuta .\scripts\run.ps1"
