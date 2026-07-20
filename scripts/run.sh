#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH=backend/src uv run uvicorn expense_agent.main:create_app --factory --host 127.0.0.1 --port 8765
