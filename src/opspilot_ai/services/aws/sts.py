from opspilot_ai.core.config import Settings
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.errors import (
    AWSFailureCode,
    AWSIntegrationError,
    aws_error_boundary,
)
from opspilot_ai.schemas.aws.connection import AWSConnectionResult


def verify_aws_connection(
    manager: AWSClientManager,
    settings: Settings,
) -> AWSConnectionResult:
    """Verify AWS connectivity and the expected caller identity."""

    region = settings.aws_region
    expected_arn = settings.aws_expected_principal_arn

    if expected_arn is None:
        return AWSConnectionResult(
            status="error",
            region=region,
            error_code="AWS_IDENTITY_NOT_CONFIGURED",
            message="Configure the expected AWS IAM principal first.",
        )

    try:
        with aws_error_boundary():
            sts = manager.get_client("sts")
            response = sts.get_caller_identity()

    except AWSIntegrationError as exc:
        return AWSConnectionResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    actual_arn = response.get("Arn")
    actual_account = response.get("Account")

    expected_account = expected_arn.split(":")[4]

    if actual_arn != expected_arn or actual_account != expected_account:
        return AWSConnectionResult(
            status="error",
            region=region,
            error_code="AWS_IDENTITY_MISMATCH",
            message="Authenticated AWS identity does not match the expected identity.",
        )

    return AWSConnectionResult(
        status="connected",
        region=region,
        identity_verified=True,
        account_id_masked=f"********{expected_account[-4:]}",
        message="AWS identity verified successfully.",
    )


def require_verified_identity(
    manager: AWSClientManager,
    settings: Settings,
) -> None:
    """Reject requests when the AWS identity cannot be verified."""

    result = verify_aws_connection(
        manager=manager,
        settings=settings,
    )

    if result.status == "connected" and result.identity_verified:
        return

    try:
        code = AWSFailureCode(result.error_code)
    except ValueError:
        code = AWSFailureCode.SDK_ERROR

    raise AWSIntegrationError(code)
