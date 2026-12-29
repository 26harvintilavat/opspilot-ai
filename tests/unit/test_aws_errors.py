from unittest.mock import Mock

import pytest
from botocore import exceptions as aws_exc

from opspilot_ai.core.config import Settings
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.errors import (
    AWSFailureCode,
    AWSIntegrationError,
    aws_error_boundary,
)


@pytest.mark.parametrize(
    ("code", "status", "expected"),
    [
        (
            "ExpiredToken",
            403,
            AWSFailureCode.SESSION_EXPIRED,
        ),
        (
            "UnauthorizedOperation",
            403,
            AWSFailureCode.ACCESS_DENIED,
        ),
        (
            "RequestLimitExceeded",
            400,
            AWSFailureCode.THROTTLED,
        ),
        (
            "InvalidInstanceID.NotFound",
            400,
            AWSFailureCode.RESOURCE_NOT_FOUND,
        ),
        (
            "InvalidParameterValue",
            400,
            AWSFailureCode.INVALID_REQUEST,
        ),
        (
            "ServiceUnavailable",
            503,
            AWSFailureCode.SERVICE_UNAVAILABLE,
        ),
        (
            "InvalidClientTokenId",
            403,
            AWSFailureCode.AUTHENTICATION_ERROR,
        ),
        (
            "UnknownError",
            400,
            AWSFailureCode.SDK_ERROR,
        ),
    ],
)
def test_aws_service_errors(
    code: str,
    status: int,
    expected: AWSFailureCode,
) -> None:

    error = aws_exc.ClientError(
        {
            "Error": {
                "Code": code,
                "Message": "Sensitive upstream details",
            },
            "ResponseMetadata": {
                "HTTPStatusCode": status,
            },
        },
        "DescribeInstances",
    )

    with pytest.raises(AWSIntegrationError) as caught:
        with aws_error_boundary():
            raise error

    assert caught.value.code == expected

    assert "Sensitive upstream details" not in str(caught.value)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            aws_exc.LoginRefreshRequired(),
            AWSFailureCode.SESSION_EXPIRED,
        ),
        (
            aws_exc.NoCredentialsError(),
            AWSFailureCode.AUTHENTICATION_ERROR,
        ),
        (
            aws_exc.ProfileNotFound(profile="missing"),
            AWSFailureCode.CONFIGURATION_ERROR,
        ),
        (
            aws_exc.EndpointConnectionError(
                endpoint_url="https://example.invalid",
            ),
            AWSFailureCode.CONNECTION_ERROR,
        ),
        (
            aws_exc.ReadTimeoutError(
                endpoint_url="https://example.invalid",
            ),
            AWSFailureCode.TIMEOUT,
        ),
        (
            aws_exc.ParamValidationError(
                report="Invalid parameter",
            ),
            AWSFailureCode.INVALID_REQUEST,
        ),
    ],
)
def test_aws_sdk_errors(
    error: Exception,
    expected: AWSFailureCode,
) -> None:
    with pytest.raises(AWSIntegrationError) as caught:
        with aws_error_boundary():
            raise error

    assert caught.value.code == expected


def test_successful_operation() -> None:
    operation = Mock(return_value={"status": "ok"})

    with aws_error_boundary():
        result = operation()

    assert result == {"status": "ok"}
    operation.assert_called_once()


def test_unexpected_programming_error() -> None:
    with pytest.raises(TypeError):
        with aws_error_boundary():
            raise TypeError("Programming error")


def test_client_creation_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory = Mock(side_effect=aws_exc.LoginRefreshRequired())

    monkeypatch.setattr(
        "opspilot_ai.integrations.aws.client.create_aws_session",
        factory,
    )

    settings = Settings(
        _env_file=None,
        aws_profile="opspilot",
        aws_region="eu-central-1",
        aws_allowed_regions=("eu-central-1",),
    )

    manager = AWSClientManager(settings)

    with pytest.raises(AWSIntegrationError) as caught:
        manager.get_client("ec2")

    assert caught.value.code == (AWSFailureCode.SESSION_EXPIRED)

    factory.assert_called_once()


def test_failed_client_creation_is_not_cached(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = Mock()
    client = Mock()

    session.client.side_effect = [
        aws_exc.NoCredentialsError(),
        client,
    ]

    monkeypatch.setattr(
        "opspilot_ai.integrations.aws.client.create_aws_session",
        Mock(return_value=session),
    )

    settings = Settings(
        _env_file=None,
        aws_profile="opspilot",
        aws_region="eu-central-1",
        aws_allowed_regions=("eu-central-1",),
    )

    manager = AWSClientManager(settings)

    with pytest.raises(AWSIntegrationError):
        manager.get_client("ec2")

    assert manager.get_client("ec2") is client
    assert manager.get_client("ec2") is client
    assert session.client.call_count == 2
