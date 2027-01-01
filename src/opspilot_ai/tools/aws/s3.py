from fastmcp import Context

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ec2 import PageSize
from opspilot_ai.schemas.aws.s3 import (
    BucketName,
    S3BucketQuery,
    S3DetailResult,
    S3ListQuery,
    S3ListResult,
    S3PageToken,
    S3PublicAccessResult,
)
from opspilot_ai.services.aws import s3


def list_s3_buckets(
    ctx: Context,
    region: AWSRegion | None = None,
    page_size: PageSize = 50,
    next_token: S3PageToken | None = None,
) -> S3ListResult:
    """List general purpose S3 buckets in the selected region.

    Returns bucket metadata only. Use the returned next_token
    with the same region to retrieve additional pages.
    """

    return s3.list_buckets(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=S3ListQuery(
            region=region,
            page_size=page_size,
            next_token=next_token,
        ),
    )


def get_s3_bucket_details(
    ctx: Context,
    bucket_name: BucketName,
    region: AWSRegion | None = None,
) -> S3DetailResult:
    """Inspect S3 bucket versioning and default encryption.

    Does not read or list stored objects.
    """

    return s3.get_bucket_details(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=S3BucketQuery(
            bucket_name=bucket_name,
            region=region,
        ),
    )


def get_s3_bucket_public_access(
    ctx: Context,
    bucket_name: BucketName,
    region: AWSRegion | None = None,
) -> S3PublicAccessResult:
    """Inspect bucket-level public access block and policy status.

    Does not establish effective public accessibility because
    account settings, ACLs and other access paths are not checked.
    """

    return s3.get_bucket_public_access(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=S3BucketQuery(
            bucket_name=bucket_name,
            region=region,
        ),
    )
