from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from pydantic import ValidationError

from opspilot_ai.core.config import Settings
from opspilot_ai.schemas.aws.s3 import S3BucketQuery, S3ListQuery
from opspilot_ai.services.aws.s3 import (
    get_bucket_details,
    get_bucket_public_access,
    list_buckets,
)

REGION = "eu-central-1"
ACCOUNT = "123456789012"
ARN = f"arn:aws:iam::{ACCOUNT}:user/opspilot-dev"
BUCKET = "opspilot-test-bucket"


@pytest.fixture
def aws_context():
    settings = Settings(
        aws_region=REGION,
        aws_allowed_regions=(REGION,),
        aws_expected_principal_arn=ARN,
    )

    manager = MagicMock()
    sts = MagicMock()
    s3 = MagicMock()

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": ARN,
    }

    s3.get_bucket_location.return_value = {
        "LocationConstraint": REGION,
    }

    clients = {
        "sts": sts,
        "s3": s3,
    }

    manager.get_client.side_effect = lambda service, region=None: clients[service]

    return manager, settings, sts, s3


def test_list_buckets(aws_context):
    manager, settings, _, s3 = aws_context

    s3.list_buckets.return_value = {
        "Buckets": [
            {
                "Name": BUCKET,
                "BucketRegion": REGION,
            }
        ],
        "ContinuationToken": "next-page",
    }

    result = list_buckets(
        manager,
        settings,
        S3ListQuery(),
    )

    assert result.status == "ok"
    assert len(result.buckets) == 1
    assert result.buckets[0].bucket_name == BUCKET
    assert result.next_token == "next-page"

    s3.list_buckets.assert_called_once_with(
        BucketRegion=REGION,
        MaxBuckets=50,
    )


def test_list_empty_buckets(aws_context):
    manager, settings, _, s3 = aws_context

    s3.list_buckets.return_value = {
        "Buckets": [],
    }

    result = list_buckets(
        manager,
        settings,
        S3ListQuery(),
    )

    assert result.status == "ok"
    assert result.buckets == []


def test_list_buckets_pagination(aws_context):
    manager, settings, _, s3 = aws_context

    s3.list_buckets.return_value = {
        "Buckets": [],
    }

    result = list_buckets(
        manager,
        settings,
        S3ListQuery(next_token="next-page"),
    )

    assert result.status == "ok"

    s3.list_buckets.assert_called_once_with(
        BucketRegion=REGION,
        MaxBuckets=50,
        ContinuationToken="next-page",
    )


def test_bucket_details(aws_context):
    manager, settings, _, s3 = aws_context

    s3.get_bucket_versioning.return_value = {
        "Status": "Enabled",
    }

    s3.get_bucket_encryption.return_value = {
        "ServerSideEncryptionConfiguration": {
            "Rules": [
                {
                    "ApplyServerSideEncryptionByDefault": {
                        "SSEAlgorithm": "AES256",
                    }
                }
            ]
        }
    }

    result = get_bucket_details(
        manager,
        settings,
        S3BucketQuery(bucket_name=BUCKET),
    )

    assert result.status == "ok"
    assert result.bucket is not None
    assert result.bucket.versioning_status == "Enabled"
    assert result.bucket.encryption_algorithms == ["AES256"]

    s3.get_bucket_encryption.assert_called_once_with(
        Bucket=BUCKET,
        ExpectedBucketOwner=ACCOUNT,
    )


def test_public_access_configuration(aws_context):
    manager, settings, _, s3 = aws_context

    s3.get_public_access_block.return_value = {
        "PublicAccessBlockConfiguration": {
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        }
    }

    s3.get_bucket_policy_status.return_value = {
        "PolicyStatus": {
            "IsPublic": False,
        }
    }

    result = get_bucket_public_access(
        manager,
        settings,
        S3BucketQuery(bucket_name=BUCKET),
    )

    assert result.status == "ok"
    assert result.public_access is not None

    access = result.public_access

    assert access.bucket_policy_present is True
    assert access.policy_is_public is False
    assert access.public_access_block is not None
    assert access.public_access_block.block_public_acls is True


def test_missing_public_access_configuration(aws_context):
    manager, settings, _, s3 = aws_context

    s3.get_public_access_block.side_effect = ClientError(
        {
            "Error": {
                "Code": "NoSuchPublicAccessBlockConfiguration",
            }
        },
        "GetPublicAccessBlock",
    )

    s3.get_bucket_policy_status.side_effect = ClientError(
        {
            "Error": {
                "Code": "NoSuchBucketPolicy",
            }
        },
        "GetBucketPolicyStatus",
    )

    result = get_bucket_public_access(
        manager,
        settings,
        S3BucketQuery(bucket_name=BUCKET),
    )

    assert result.status == "ok"
    assert result.public_access is not None
    assert result.public_access.public_access_block is None
    assert result.public_access.bucket_policy_present is False
    assert result.public_access.policy_is_public is None


def test_access_denied(aws_context):
    manager, settings, _, s3 = aws_context

    s3.list_buckets.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDenied",
                "Message": "Sensitive AWS error details",
            }
        },
        "ListBuckets",
    )

    result = list_buckets(
        manager,
        settings,
        S3ListQuery(),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_ACCESS_DENIED"
    assert result.message is not None
    assert "Sensitive AWS error details" not in result.message


def test_disallowed_region(aws_context):
    manager, settings, _, _ = aws_context

    result = list_buckets(
        manager,
        settings,
        S3ListQuery(region="eu-north-1"),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_CONFIGURATION_ERROR"

    manager.get_client.assert_not_called()


def test_bucket_region_mismatch(aws_context):
    manager, settings, _, s3 = aws_context

    s3.get_bucket_location.return_value = {
        "LocationConstraint": "eu-west-1",
    }

    result = get_bucket_details(
        manager,
        settings,
        S3BucketQuery(bucket_name=BUCKET),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_INVALID_REQUEST"

    s3.get_bucket_versioning.assert_not_called()
    s3.get_bucket_encryption.assert_not_called()


def test_identity_mismatch(aws_context):
    manager, settings, sts, s3 = aws_context

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": f"arn:aws:iam::{ACCOUNT}:root",
    }

    result = list_buckets(
        manager,
        settings,
        S3ListQuery(),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_IDENTITY_MISMATCH"

    s3.list_buckets.assert_not_called()


@pytest.mark.parametrize(
    "bucket_name",
    [
        "INVALID_BUCKET",
        "ab",
        "https://example.com",
        "bucket with spaces",
    ],
)
def test_invalid_bucket_name(bucket_name):
    with pytest.raises(ValidationError):
        S3BucketQuery(bucket_name=bucket_name)
