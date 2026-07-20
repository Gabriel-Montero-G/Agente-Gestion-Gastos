from pathlib import Path

from platformdirs import user_data_path


def default_data_dir() -> Path:
    return Path(user_data_path("PersonalExpenseAgent", "Beregabri", ensure_exists=False))


def ensure_data_dirs(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for relative in ("backup", "tmp/import-sessions", "logs"):
        (root / relative).mkdir(parents=True, exist_ok=True)

