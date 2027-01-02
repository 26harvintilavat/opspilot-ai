from fastmcp import Context

from opspilot_ai.schemas.aws.connection import AWSConnectionResult
from opspilot_ai.services.aws.sts import verify_aws_connection


def check_aws_connection(ctx: Context) -> AWSConnectionResult:
    """Check AWS connectivity and verify the configured IAM identity."""

    settings = ctx.lifespan_context["settings"]
    manager = ctx.lifespan_context["aws_manager"]

    return verify_aws_connection(
        manager=manager,
        settings=settings,
    )
