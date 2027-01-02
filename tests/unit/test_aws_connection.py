from unittest.mock import Mock

import pytest
from botocore.exceptions import LoginRefreshRequired
from pydantic import ValidationError

from opspilot_ai.core.config import Settings
from opspilot_ai.services.aws.sts import verify_aws_connection

EXPECTED_ARN = "arn:aws:iam::123456789012:user/opspilot-dev"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        aws_expected_principal_arn=EXPECTED_ARN,
    )


@pytest.fixture
def manager() -> Mock:
    manager = Mock()

    manager.get_client.return_value.get_caller_identity.return_value = {
        "Account": "123456789012",
        "Arn": EXPECTED_ARN,
        "UserId": "example-user-id",
    }

    return manager


def test_successful_connection(
    settings: Settings,
    manager: Mock,
) -> None:
    result = verify_aws_connection(manager, settings)

    assert result.status == "connected"
    assert result.identity_verified is True
    assert result.region == "eu-central-1"
    assert result.account_id_masked == "********9012"
    assert result.error_code is None

    manager.get_client.assert_called_once_with("sts")


def test_missing_expected_identity(
    settings: Settings,
    manager: Mock,
) -> None:
    settings = settings.model_copy(update={"aws_expected_principal_arn": None})

    result = verify_aws_connection(manager, settings)

    assert result.status == "error"
    assert result.identity_verified is False
    assert result.error_code == "AWS_IDENTITY_NOT_CONFIGURED"

    manager.get_client.assert_not_called()


@pytest.mark.parametrize(
    ("account", "arn"),
    [
        (
            "123456789012",
            "arn:aws:iam::123456789012:root",
        ),
        (
            "999999999999",
            "arn:aws:iam::999999999999:user/opspilot-dev",
        ),
        (
            "123456789012",
            "arn:aws:iam::123456789012:user/other-user",
        ),
    ],
)
def test_unexpected_identity(
    settings: Settings,
    manager: Mock,
    account: str,
    arn: str,
) -> None:
    manager.get_client.return_value.get_caller_identity.return_value = {
        "Account": account,
        "Arn": arn,
    }

    result = verify_aws_connection(manager, settings)

    assert result.status == "error"
    assert result.identity_verified is False
    assert result.account_id_masked is None
    assert result.error_code == "AWS_IDENTITY_MISMATCH"


def test_expired_credentials(
    settings: Settings,
    manager: Mock,
) -> None:
    manager.get_client.return_value.get_caller_identity.side_effect = LoginRefreshRequired()

    result = verify_aws_connection(manager, settings)

    assert result.status == "error"
    assert result.identity_verified is False
    assert result.error_code == "AWS_SESSION_EXPIRED"


def test_root_arn_configuration_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            aws_expected_principal_arn=("arn:aws:iam::123456789012:root"),
        )
