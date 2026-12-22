
from pathlib import Path

import pytest
from pydantic import ValidationError

from opspilot_ai.core.config import Settings, load_settings
from opspilot_ai.core.exceptions import ConfigurationError


def test_default_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPSPILOT_ENVIRONMENT", raising=False)
    monkeypatch.delenv("OPSPILOT_LOG_LEVEL", raising=False)

    settings = Settings(_env_file=None)

    assert settings.environment == "development"
    assert settings.log_level == "INFO"


def test_environment_variable_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPSPILOT_LOG_LEVEL", "DEBUG")

    settings = Settings(_env_file=None)

    assert settings.log_level == "DEBUG"


def test_invalid_log_level(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPSPILOT_LOG_LEVEL", "INVALID")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_dotenv_loading(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPSPILOT_ENVIRONMENT", raising=False)
    monkeypatch.delenv("OPSPILOT_LOG_LEVEL", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "OPSPILOT_ENVIRONMENT=testing\n"
        "OPSPILOT_LOG_LEVEL=DEBUG\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.environment == "testing"
    assert settings.log_level == "DEBUG"


def test_invalid_configuration_is_wrapped(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPSPILOT_LOG_LEVEL", "INVALID")

    with pytest.raises(ConfigurationError):
        load_settings()
