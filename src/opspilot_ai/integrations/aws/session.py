import boto3
from boto3.session import Session

from opspilot_ai.core.config import Settings


def create_aws_session(settings: Settings) -> Session:
    """Create an AWS session using the configured profile."""

    return boto3.Session(
        profile_name=settings.aws_profile,
        region_name=settings.aws_region,
    )
