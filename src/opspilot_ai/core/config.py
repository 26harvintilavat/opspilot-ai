from typing import Literal

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from opspilot_ai.core.exceptions import ConfigurationError

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
Environment = Literal["development", "testing", "production"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="OPSPILOT_",
        extra="forbid",
    )

    environment: Environment = "development"
    log_level: LogLevel = "INFO"


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError:
        raise ConfigurationError(
            "Invalid OpsPilot configuration. Check environment settings."
        ) from None
