#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync --group dev
npm --prefix frontend install
PYTHONPATH=backend/src uv run python scripts/export_openapi.py
npm --prefix frontend run types:api
npm --prefix frontend run build
printf 'Instalación completa. Ejecuta ./scripts/run.sh\n'
