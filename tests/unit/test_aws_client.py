import os
from unittest.mock import Mock

import pytest

from opspilot_ai.core.config import Settings
from opspilot_ai.core.exceptions import ConfigurationError, IntegrationError
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.session import create_aws_session


@pytest.fixture(autouse=True)
def isolate_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in list(os.environ):
        if key.upper().startswith("OPSPILOT_"):
            monkeypatch.delenv(key, raising=False)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture
def mock_session(
    monkeypatch: pytest.MonkeyPatch,
) -> Mock:
    session = Mock()

    monkeypatch.setattr(
        "opspilot_ai.integrations.aws.client.create_aws_session",
        Mock(return_value=session),
    )

    return session


def test_create_aws_session(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_factory = Mock()

    monkeypatch.setattr(
        "opspilot_ai.integrations.aws.session.boto3.Session",
        session_factory,
    )

    result = create_aws_session(settings)

    session_factory.assert_called_once_with(
        profile_name="opspilot",
        region_name="eu-central-1",
    )

    assert result is session_factory.return_value


def test_lazy_initialization(
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory = Mock()

    monkeypatch.setattr(
        "opspilot_ai.integrations.aws.client.create_aws_session",
        factory,
    )

    AWSClientManager(settings)

    factory.assert_not_called()


def test_client_creation(
    settings: Settings,
    mock_session: Mock,
) -> None:
    manager = AWSClientManager(settings)

    client = manager.get_client("ec2")

    assert client is mock_session.client.return_value

    kwargs = mock_session.client.call_args.kwargs

    assert kwargs["service_name"] == "ec2"
    assert kwargs["region_name"] == "eu-central-1"


def test_client_reuse(
    settings: Settings,
    mock_session: Mock,
) -> None:
    manager = AWSClientManager(settings)

    first = manager.get_client("ec2")
    second = manager.get_client("ec2")

    assert first is second

    mock_session.client.assert_called_once()


def test_different_services(
    settings: Settings,
    mock_session: Mock,
) -> None:
    mock_session.client.side_effect = [
        Mock(),
        Mock(),
    ]

    manager = AWSClientManager(settings)

    ec2 = manager.get_client("ec2")
    s3 = manager.get_client("s3")

    assert ec2 is not s3
    assert mock_session.client.call_count == 2


def test_different_allowed_regions(
    mock_session: Mock,
) -> None:
    settings = Settings(
        _env_file=None,
        aws_allowed_regions=(
            "eu-central-1",
            "ap-south-1",
        ),
    )

    mock_session.client.side_effect = [
        Mock(),
        Mock(),
    ]

    manager = AWSClientManager(settings)

    frankfurt = manager.get_client("ec2", "eu-central-1")

    mumbai = manager.get_client("ec2", "ap-south-1")

    assert frankfurt is not mumbai
    assert mock_session.client.call_count == 2


@pytest.mark.parametrize(
    "region",
    ["ap-south-1", ""],
)
def test_disallowed_region(
    settings: Settings,
    mock_session: Mock,
    region: str,
) -> None:
    manager = AWSClientManager(settings)

    with pytest.raises(ConfigurationError):
        manager.get_client("ec2", region)

    mock_session.client.assert_not_called()


def test_unsupported_service(
    settings: Settings,
    mock_session: Mock,
) -> None:
    manager = AWSClientManager(settings)

    with pytest.raises(ConfigurationError):
        manager.get_client("iam")

    mock_session.client.assert_not_called()


def test_client_configuration(
    settings: Settings,
    mock_session: Mock,
) -> None:
    manager = AWSClientManager(settings)

    manager.get_client("ec2")

    config = mock_session.client.call_args.kwargs["config"]

    assert config.connect_timeout == 5
    assert config.read_timeout == 15
    assert config.retries["mode"] == "standard"
    assert config.retries["total_max_attempts"] == 3
    assert config.ignore_configured_endpoint_urls is True


def test_close_manager(
    settings: Settings,
    mock_session: Mock,
) -> None:
    manager = AWSClientManager(settings)

    client = manager.get_client("ec2")

    manager.close()

    client.close.assert_called_once()

    with pytest.raises(IntegrationError):
        manager.get_client("ec2")
