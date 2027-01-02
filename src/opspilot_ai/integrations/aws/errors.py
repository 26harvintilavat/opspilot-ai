import logging
from collections.abc import Iterator
from contextlib import contextmanager
from enum import StrEnum

from botocore import exceptions as aws_exc

from opspilot_ai.core.exceptions import IntegrationError

logger = logging.getLogger(__name__)


class AWSFailureCode(StrEnum):
    CONFIGURATION_ERROR = "AWS_CONFIGURATION_ERROR"
    AUTHENTICATION_ERROR = "AWS_AUTHENTICATION_ERROR"
    SESSION_EXPIRED = "AWS_SESSION_EXPIRED"
    ACCESS_DENIED = "AWS_ACCESS_DENIED"
    CONNECTION_ERROR = "AWS_CONNECTION_ERROR"
    TIMEOUT = "AWS_TIMEOUT"
    THROTTLED = "AWS_THROTTLED"
    RESOURCE_NOT_FOUND = "AWS_RESOURCE_NOT_FOUND"
    INVALID_REQUEST = "AWS_INVALID_REQUEST"
    SERVICE_UNAVAILABLE = "AWS_SERVICE_UNAVAILABLE"
    SDK_ERROR = "AWS_SDK_ERROR"
    IDENTITY_NOT_CONFIGURED = "AWS_IDENTITY_NOT_CONFIGURED"
    IDENTITY_MISMATCH = "AWS_IDENTITY_MISMATCH"


ERROR_MESSAGES = {
    AWSFailureCode.CONFIGURATION_ERROR: "Check the configured AWS profile and region.",
    AWSFailureCode.AUTHENTICATION_ERROR: "AWS authentication failed. Check your credentials.",
    AWSFailureCode.SESSION_EXPIRED: (
        "AWS session expired. Reauthenticate using your configured profile."
    ),
    AWSFailureCode.ACCESS_DENIED: "AWS denied access. Check IAM permissions.",
    AWSFailureCode.CONNECTION_ERROR: "Unable to connect to AWS. Check network connectivity.",
    AWSFailureCode.TIMEOUT: "The AWS request timed out.",
    AWSFailureCode.THROTTLED: "AWS request rate limit reached. Try again later.",
    AWSFailureCode.RESOURCE_NOT_FOUND: "The requested AWS resource was not found.",
    AWSFailureCode.INVALID_REQUEST: "AWS rejected the request parameters.",
    AWSFailureCode.SERVICE_UNAVAILABLE: "The AWS service is temporarily unavailable.",
    AWSFailureCode.SDK_ERROR: "An unexpected AWS SDK error occurred.",
    AWSFailureCode.IDENTITY_NOT_CONFIGURED: ("Configure the expected AWS IAM principal first."),
    AWSFailureCode.IDENTITY_MISMATCH: (
        "Authenticated AWS identity does not match the expected identity."
    ),
}


class AWSIntegrationError(IntegrationError):
    """Controlled AWS integration failure."""

    def __init__(self, code: AWSFailureCode) -> None:
        self.code = code
        super().__init__(ERROR_MESSAGES[code])


def classify_client_error(
    exc: aws_exc.ClientError,
) -> AWSFailureCode:
    error = exc.response.get("Error", {})
    code = error.get("Code", "")

    status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode", 0)

    if code in {
        "ExpiredToken",
        "ExpiredTokenException",
        "RequestExpired",
    }:
        return AWSFailureCode.SESSION_EXPIRED

    if code in {
        "InvalidClientTokenId",
        "UnrecognizedClientException",
        "InvalidAccessKeyId",
        "SignatureDoesNotMatch",
        "AuthFailure",
    }:
        return AWSFailureCode.AUTHENTICATION_ERROR

    if (
        code
        in {
            "AccessDenied",
            "AccessDeniedException",
            "UnauthorizedOperation",
        }
        or status == 403
    ):
        return AWSFailureCode.ACCESS_DENIED

    if (
        code
        in {
            "Throttling",
            "ThrottlingException",
            "RequestLimitExceeded",
            "TooManyRequestsException",
            "SlowDown",
        }
        or status == 429
    ):
        return AWSFailureCode.THROTTLED

    if code in {
        "InvalidInstanceID.NotFound",
        "InvalidGroup.NotFound",
        "InvalidVolume.NotFound",
        "NoSuchBucket",
        "ResourceNotFoundException",
    }:
        return AWSFailureCode.RESOURCE_NOT_FOUND

    if code in {
        "InvalidParameterValue",
        "InvalidParameterCombination",
        "ValidationError",
        "ValidationException",
        "InvalidInstanceID.Malformed",
    }:
        return AWSFailureCode.INVALID_REQUEST

    if isinstance(status, int) and 500 <= status < 600:
        return AWSFailureCode.SERVICE_UNAVAILABLE

    return AWSFailureCode.SDK_ERROR


def classify_sdk_error(
    exc: aws_exc.BotoCoreError,
) -> AWSFailureCode:

    if isinstance(
        exc,
        (
            aws_exc.ProfileNotFound,
            aws_exc.ConfigParseError,
            aws_exc.InvalidConfigError,
            aws_exc.NoRegionError,
        ),
    ):
        return AWSFailureCode.CONFIGURATION_ERROR

    if isinstance(
        exc,
        (
            aws_exc.LoginRefreshRequired,
            aws_exc.UnauthorizedSSOTokenError,
        ),
    ):
        return AWSFailureCode.SESSION_EXPIRED

    if isinstance(exc, aws_exc.LoginInsufficientPermissions):
        return AWSFailureCode.ACCESS_DENIED

    if isinstance(
        exc,
        (
            aws_exc.NoCredentialsError,
            aws_exc.PartialCredentialsError,
            aws_exc.CredentialRetrievalError,
            aws_exc.LoginError,
            aws_exc.SSOError,
        ),
    ):
        return AWSFailureCode.AUTHENTICATION_ERROR

    if isinstance(
        exc,
        (
            aws_exc.ConnectTimeoutError,
            aws_exc.ReadTimeoutError,
        ),
    ):
        return AWSFailureCode.TIMEOUT

    if isinstance(
        exc,
        (
            aws_exc.ConnectionError,
            aws_exc.ConnectionClosedError,
            aws_exc.SSLError,
        ),
    ):
        return AWSFailureCode.CONNECTION_ERROR

    if isinstance(exc, aws_exc.ParamValidationError):
        return AWSFailureCode.INVALID_REQUEST

    return AWSFailureCode.SDK_ERROR


@contextmanager
def aws_error_boundary() -> Iterator[None]:
    """Translate AWS SDK errors into application errors."""

    try:
        yield

    except aws_exc.ClientError as exc:
        code = classify_client_error(exc)

        logger.warning(
            "AWS service request failed: %s",
            code.value,
        )

        raise AWSIntegrationError(code) from None

    except aws_exc.BotoCoreError as exc:
        code = classify_sdk_error(exc)

        logger.warning(
            "AWS SDK operation failed: %s",
            code.value,
        )

        raise AWSIntegrationError(code) from None
