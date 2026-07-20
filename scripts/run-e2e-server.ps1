$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONPATH = (Resolve-Path "backend/src").Path
$env:DATA_DIR = (Join-Path $root ".e2e-data")
& ".venv\Scripts\python.exe" -m uvicorn expense_agent.main:create_app --factory --host 127.0.0.1 --port 8765
