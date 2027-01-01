from typing import Any

from botocore.client import BaseClient
from botocore.exceptions import ClientError

from opspilot_ai.core.config import Settings
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.errors import (
    AWSFailureCode,
    AWSIntegrationError,
    aws_error_boundary,
)
from opspilot_ai.schemas.aws.s3 import (
    S3BucketDetails,
    S3BucketInfo,
    S3BucketQuery,
    S3DetailResult,
    S3ListQuery,
    S3ListResult,
    S3PublicAccessBlock,
    S3PublicAccessInfo,
    S3PublicAccessResult,
)
from opspilot_ai.services.aws.sts import require_verified_identity


def _get_verified_client(
    manager: AWSClientManager,
    settings: Settings,
    region: str,
) -> BaseClient:
    """Verify the region and AWS identity before accessing S3."""

    if region not in settings.aws_allowed_regions:
        raise AWSIntegrationError(AWSFailureCode.CONFIGURATION_ERROR)

    require_verified_identity(manager, settings)

    return manager.get_client("s3", region)


def _get_expected_owner(settings: Settings) -> str:
    """Extract the expected account ID from the configured ARN."""

    if settings.aws_expected_principal_arn is None:
        raise AWSIntegrationError(AWSFailureCode.IDENTITY_NOT_CONFIGURED)

    return settings.aws_expected_principal_arn.split(":")[4]


def _verify_bucket_region(
    client: BaseClient,
    bucket_name: str,
    expected_owner: str,
    region: str,
) -> None:
    """Reject buckets outside the selected region."""

    response = client.get_bucket_location(
        Bucket=bucket_name,
        ExpectedBucketOwner=expected_owner,
    )

    location = response.get("LocationConstraint")

    if location is None:
        location = "us-east-1"
    elif location == "EU":
        location = "eu-west-1"

    if location != region:
        raise AWSIntegrationError(AWSFailureCode.INVALID_REQUEST)


def _get_encryption_algorithms(
    client: BaseClient,
    params: dict[str, str],
) -> list[str] | None:
    """Retrieve configured encryption algorithms without key IDs."""

    try:
        response = client.get_bucket_encryption(**params)

    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ServerSideEncryptionConfigurationNotFoundError":
            return None

        raise

    rules = response.get("ServerSideEncryptionConfiguration", {}).get("Rules", [])

    algorithms = {rule["ApplyServerSideEncryptionByDefault"]["SSEAlgorithm"] for rule in rules}

    return sorted(algorithms) or None


def _get_public_access_block(
    client: BaseClient,
    params: dict[str, str],
) -> S3PublicAccessBlock | None:
    """Retrieve bucket-level public access block settings."""

    try:
        response = client.get_public_access_block(**params)

    except ClientError as exc:
        if exc.response["Error"]["Code"] == "NoSuchPublicAccessBlockConfiguration":
            return None

        raise

    config = response["PublicAccessBlockConfiguration"]

    return S3PublicAccessBlock(
        block_public_acls=config["BlockPublicAcls"],
        ignore_public_acls=config["IgnorePublicAcls"],
        block_public_policy=config["BlockPublicPolicy"],
        restrict_public_buckets=config["RestrictPublicBuckets"],
    )


def _get_policy_status(
    client: BaseClient,
    params: dict[str, str],
) -> tuple[bool, bool | None]:
    """Return whether a policy exists and whether it is public."""

    try:
        response = client.get_bucket_policy_status(**params)

    except ClientError as exc:
        if exc.response["Error"]["Code"] == "NoSuchBucketPolicy":
            return False, None

        raise

    return True, response["PolicyStatus"]["IsPublic"]


def list_buckets(
    manager: AWSClientManager,
    settings: Settings,
    query: S3ListQuery,
) -> S3ListResult:
    """Retrieve one page of general purpose S3 buckets."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = _get_verified_client(manager, settings, region)

            params: dict[str, Any] = {
                "BucketRegion": region,
                "MaxBuckets": query.page_size,
            }

            if query.next_token is not None:
                params["ContinuationToken"] = query.next_token

            response = client.list_buckets(**params)

            buckets = []

            for bucket in response.get("Buckets", []):
                if bucket.get("BucketRegion") != region:
                    raise AWSIntegrationError(AWSFailureCode.SDK_ERROR)

                buckets.append(
                    S3BucketInfo(
                        bucket_name=bucket["Name"],
                        region=region,
                        created_at=bucket.get("CreationDate"),
                    )
                )

    except AWSIntegrationError as exc:
        return S3ListResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return S3ListResult(
        status="ok",
        region=region,
        buckets=buckets,
        next_token=response.get("ContinuationToken"),
    )


def get_bucket_details(
    manager: AWSClientManager,
    settings: Settings,
    query: S3BucketQuery,
) -> S3DetailResult:
    """Retrieve bucket versioning and encryption configuration."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = _get_verified_client(manager, settings, region)

            expected_owner = _get_expected_owner(settings)

            _verify_bucket_region(
                client,
                query.bucket_name,
                expected_owner,
                region,
            )

            params = {
                "Bucket": query.bucket_name,
                "ExpectedBucketOwner": expected_owner,
            }

            versioning = client.get_bucket_versioning(**params)

            encryption = _get_encryption_algorithms(client, params)

    except AWSIntegrationError as exc:
        return S3DetailResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return S3DetailResult(
        status="ok",
        region=region,
        bucket=S3BucketDetails(
            bucket_name=query.bucket_name,
            region=region,
            versioning_status=versioning.get("Status", "NotEnabled"),
            encryption_algorithms=encryption,
        ),
    )


def get_bucket_public_access(
    manager: AWSClientManager,
    settings: Settings,
    query: S3BucketQuery,
) -> S3PublicAccessResult:
    """Retrieve bucket-level public access configuration."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = _get_verified_client(manager, settings, region)

            expected_owner = _get_expected_owner(settings)

            _verify_bucket_region(
                client,
                query.bucket_name,
                expected_owner,
                region,
            )

            params = {
                "Bucket": query.bucket_name,
                "ExpectedBucketOwner": expected_owner,
            }

            access_block = _get_public_access_block(client, params)

            policy_present, is_public = _get_policy_status(client, params)

    except AWSIntegrationError as exc:
        return S3PublicAccessResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return S3PublicAccessResult(
        status="ok",
        region=region,
        public_access=S3PublicAccessInfo(
            bucket_name=query.bucket_name,
            region=region,
            public_access_block=access_block,
            bucket_policy_present=policy_present,
            policy_is_public=is_public,
        ),
    )
