import json
from pathlib import Path

from expense_agent.config import AppSettings
from expense_agent.main import create_app

root = Path(__file__).parents[1]
settings = AppSettings(data_dir=root / ".openapi-data", database_url="sqlite:///:memory:")
schema = create_app(settings).openapi()
(root / "openapi.json").write_text(
    json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
