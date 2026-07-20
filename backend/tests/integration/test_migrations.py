from pathlib import Path

from expense_agent.infrastructure.db import Database
from sqlalchemy import text


def test_initialize_applies_versioned_migration_and_seed(tmp_path: Path) -> None:
    database = Database(f"sqlite:///{tmp_path / 'app.sqlite3'}")
    database.initialize()
    database.initialize()
    with database.engine.connect() as connection:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        category_count = connection.execute(text("SELECT COUNT(*) FROM categories")).scalar_one()
        settings_count = connection.execute(text("SELECT COUNT(*) FROM user_settings")).scalar_one()
    assert revision == "0001_initial"
    assert category_count >= 15
    assert settings_count == 1

