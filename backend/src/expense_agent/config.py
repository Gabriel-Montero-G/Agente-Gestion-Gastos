from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from expense_agent.paths import default_data_dir


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    app_name: str = "Personal Expense Agent"
    version: str = "0.1.0"
    schema_version: str = "1"
    host: str = "127.0.0.1"
    port: int = 8765
    data_dir: Path = Field(default_factory=default_data_dir)
    database_url: str | None = None
    llm_provider: Literal["openai", "compatible"] = Field(
        default="compatible", validation_alias="LLM_PROVIDER"
    )
    llm_api_key: str | None = Field(default=None, validation_alias="LLM_API_KEY", repr=False)
    llm_base_url: str = Field(
        default="https://openrouter.ai/api/v1", validation_alias="LLM_BASE_URL"
    )
    llm_model: str = Field(
        default="nvidia/nemotron-nano-9b-v2:free", validation_alias="LLM_MODEL"
    )
    llm_api_mode: Literal["responses", "chat_completions"] = Field(
        default="chat_completions", validation_alias="LLM_API_MODE"
    )
    llm_supports_structured_outputs: bool = Field(
        default=True, validation_alias="LLM_SUPPORTS_STRUCTURED_OUTPUTS"
    )

    @field_validator("host")
    @classmethod
    def loopback_only(cls, value: str) -> str:
        if value not in {"127.0.0.1", "localhost"}:
            raise ValueError("the local application must bind to loopback")
        return value

    @field_validator("llm_base_url")
    @classmethod
    def safe_provider_url(cls, value: str) -> str:
        lowered = value.lower()
        if "@" in value or "?" in value:
            raise ValueError("LLM_BASE_URL cannot contain credentials or query parameters")
        if not lowered.startswith("https://") and not lowered.startswith(
            ("http://127.0.0.1", "http://localhost")
        ):
            raise ValueError("LLM_BASE_URL must use HTTPS unless it targets loopback")
        return value.rstrip("/")

    @model_validator(mode="after")
    def complete_database_url(self) -> "AppSettings":
        self.data_dir = self.data_dir.expanduser().resolve()
        if self.database_url is None:
            self.database_url = f"sqlite:///{(self.data_dir / 'app.sqlite3').as_posix()}"
        return self

