import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from opspilot_ai.core.config import Settings, load_settings
from opspilot_ai.core.exceptions import ConfigurationError


@pytest.fixture(autouse=True)
def isolate_settings_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in list(os.environ):
        if key.upper().startswith("OPSPILOT_"):
            monkeypatch.delenv(key, raising=False)


def test_default_aws_settings() -> None:
    settings = Settings(_env_file=None)

    assert settings.aws_profile == "opspilot"
    assert settings.aws_region == "eu-central-1"
    assert settings.aws_allowed_regions == ("eu-central-1",)
    assert settings.aws_connect_timeout == 5
    assert settings.aws_read_timeout == 15
    assert settings.aws_total_max_attempts == 3


def test_aws_environment_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "OPSPILOT_AWS_CONNECT_TIMEOUT",
        "8",
    )

    settings = Settings(_env_file=None)

    assert settings.aws_connect_timeout == 8


def test_aws_dotenv_loading(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"

    env_file.write_text(
        "OPSPILOT_AWS_PROFILE=test-profile\n"
        "OPSPILOT_AWS_REGION=ap-south-1\n"
        'OPSPILOT_AWS_ALLOWED_REGIONS=["ap-south-1"]\n',
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.aws_profile == "test-profile"
    assert settings.aws_region == "ap-south-1"
    assert settings.aws_allowed_regions == ("ap-south-1",)


def test_multiple_allowed_regions() -> None:
    settings = Settings(
        _env_file=None,
        aws_region="ap-south-1",
        aws_allowed_regions=(
            "eu-central-1",
            "ap-south-1",
        ),
    )

    assert settings.aws_region == "ap-south-1"
    assert "eu-central-1" in settings.aws_allowed_regions


def test_disallowed_default_region() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            aws_region="ap-south-1",
            aws_allowed_regions=("eu-central-1",),
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("aws_profile", ""),
        ("aws_profile", "   "),
        ("aws_region", "invalid-region"),
        ("aws_allowed_regions", ()),
        ("aws_allowed_regions", ("invalid",)),
        ("aws_connect_timeout", 0),
        ("aws_connect_timeout", 11),
        ("aws_read_timeout", 0),
        ("aws_read_timeout", 61),
        ("aws_total_max_attempts", 0),
        ("aws_total_max_attempts", 6),
    ],
)
def test_invalid_aws_settings(
    field: str,
    value: object,
) -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            **{field: value},
        )


def test_malformed_region_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    monkeypatch.setenv(
        "OPSPILOT_AWS_ALLOWED_REGIONS",
        "not-valid-json",
    )

    with pytest.raises(ConfigurationError):
        load_settings()


def test_environment_overrides_dotenv(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_file = tmp_path / ".env"

    env_file.write_text(
        "OPSPILOT_AWS_CONNECT_TIMEOUT=5\n",
        encoding="utf-8",
    )

    monkeypatch.setenv(
        "OPSPILOT_AWS_CONNECT_TIMEOUT",
        "8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.aws_connect_timeout == 8
