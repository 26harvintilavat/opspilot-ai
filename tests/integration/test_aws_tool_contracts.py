from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from botocore.exceptions import ClientError
from fastmcp import Client

from opspilot_ai.core.config import Settings
from opspilot_ai.server import create_server

REGION = "eu-central-1"
ACCOUNT = "123456789012"
ARN = f"arn:aws:iam::{ACCOUNT}:user/opspilot-dev"

INSTANCE_ID = "i-0123456789abcdef0"
VPC_ID = "vpc-0123456789abcdef0"
SUBNET_ID = "subnet-0123456789abcdef0"
GROUP_ID = "sg-0123456789abcdef0"
VOLUME_ID = "vol-0123456789abcdef0"
BUCKET = "opspilot-test-bucket"
ALARM_NAME = "opspilot-high-cpu"


def configure_mock_responses(
    sts: Mock,
    ec2: Mock,
    s3: Mock,
    cloudwatch: Mock,
) -> None:
    """Prepare deterministic AWS responses for integration tests."""

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": ARN,
    }

    # EC2
    ec2.describe_instances.return_value = {
        "Reservations": [
            {
                "Instances": [
                    {
                        "InstanceId": INSTANCE_ID,
                        "InstanceType": "t3.micro",
                        "State": {
                            "Name": "running",
                        },
                        "VpcId": VPC_ID,
                        "SubnetId": SUBNET_ID,
                        "SecurityGroups": [
                            {
                                "GroupId": GROUP_ID,
                            }
                        ],
                        "BlockDeviceMappings": [
                            {
                                "Ebs": {
                                    "VolumeId": VOLUME_ID,
                                }
                            }
                        ],
                    }
                ]
            }
        ]
    }

    ec2.describe_instance_status.return_value = {
        "InstanceStatuses": [
            {
                "InstanceId": INSTANCE_ID,
                "InstanceState": {
                    "Name": "running",
                },
                "SystemStatus": {
                    "Status": "ok",
                },
                "InstanceStatus": {
                    "Status": "ok",
                },
            }
        ]
    }

    # Networking
    ec2.describe_vpcs.return_value = {
        "Vpcs": [
            {
                "VpcId": VPC_ID,
                "CidrBlock": "10.0.0.0/16",
                "State": "available",
                "IsDefault": False,
            }
        ]
    }

    ec2.describe_subnets.return_value = {
        "Subnets": [
            {
                "SubnetId": SUBNET_ID,
                "VpcId": VPC_ID,
                "CidrBlock": "10.0.1.0/24",
            }
        ]
    }

    ec2.describe_security_groups.return_value = {
        "SecurityGroups": [
            {
                "GroupId": GROUP_ID,
                "GroupName": "opspilot-test",
                "VpcId": VPC_ID,
                "IpPermissions": [],
                "IpPermissionsEgress": [],
            }
        ]
    }

    # EBS
    ec2.describe_volumes.return_value = {
        "Volumes": [
            {
                "VolumeId": VOLUME_ID,
                "Size": 8,
                "VolumeType": "gp3",
                "State": "in-use",
                "Encrypted": True,
                "Attachments": [
                    {
                        "InstanceId": INSTANCE_ID,
                        "Device": "/dev/xvda",
                        "State": "attached",
                    }
                ],
            }
        ]
    }

    # S3
    s3.list_buckets.return_value = {
        "Buckets": [
            {
                "Name": BUCKET,
                "BucketRegion": REGION,
            }
        ]
    }

    s3.get_bucket_location.return_value = {
        "LocationConstraint": REGION,
    }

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

    # CloudWatch
    now = datetime.now(UTC)

    end_time = now.replace(
        minute=(now.minute // 5) * 5,
        second=0,
        microsecond=0,
    )

    cloudwatch.get_metric_data.return_value = {
        "MetricDataResults": [
            {
                "Id": "cpu",
                "StatusCode": "Complete",
                "Timestamps": [
                    end_time - timedelta(minutes=10),
                    end_time - timedelta(minutes=5),
                ],
                "Values": [20.0, 40.0],
            }
        ]
    }

    cloudwatch.describe_alarms.return_value = {
        "MetricAlarms": [
            {
                "AlarmName": ALARM_NAME,
                "StateValue": "OK",
                "Namespace": "AWS/EC2",
                "MetricName": "CPUUtilization",
                "Threshold": 80.0,
                "Period": 300,
            }
        ],
        "CompositeAlarms": [],
    }


@pytest.fixture
def aws_environment(monkeypatch):
    settings = Settings(
        _env_file=None,
        aws_profile="opspilot-test",
        aws_region=REGION,
        aws_allowed_regions=(REGION,),
        aws_expected_principal_arn=ARN,
    )

    manager = Mock(
        spec_set=["get_client", "close"],
    )

    sts = Mock(
        spec_set=["get_caller_identity"],
    )

    ec2 = Mock(
        spec_set=[
            "describe_instances",
            "describe_instance_status",
            "describe_vpcs",
            "describe_subnets",
            "describe_security_groups",
            "describe_volumes",
        ]
    )

    s3 = Mock(
        spec_set=[
            "list_buckets",
            "get_bucket_location",
            "get_bucket_versioning",
            "get_bucket_encryption",
            "get_public_access_block",
            "get_bucket_policy_status",
        ]
    )

    cloudwatch = Mock(
        spec_set=[
            "get_metric_data",
            "describe_alarms",
        ]
    )

    configure_mock_responses(
        sts,
        ec2,
        s3,
        cloudwatch,
    )

    clients = {
        "sts": sts,
        "ec2": ec2,
        "s3": s3,
        "cloudwatch": cloudwatch,
    }

    manager.get_client.side_effect = lambda service, region=None: clients[service]

    monkeypatch.setattr(
        "opspilot_ai.server.AWSClientManager",
        Mock(return_value=manager),
    )

    server = create_server(settings)

    yield SimpleNamespace(
        server=server,
        manager=manager,
        sts=sts,
        ec2=ec2,
        s3=s3,
        cloudwatch=cloudwatch,
    )

    manager.close.assert_called_once()


TOOL_CASES = [
    # EC2
    (
        "list_ec2_instances",
        {},
        "ec2",
        "describe_instances",
        ("instances", 0, "instance_id"),
        INSTANCE_ID,
    ),
    (
        "get_ec2_instance",
        {"instance_id": INSTANCE_ID},
        "ec2",
        "describe_instances",
        ("instance", "instance_id"),
        INSTANCE_ID,
    ),
    (
        "get_ec2_instance_status",
        {"instance_id": INSTANCE_ID},
        "ec2",
        "describe_instance_status",
        ("health", "available"),
        True,
    ),
    # Networking
    (
        "list_vpcs",
        {},
        "ec2",
        "describe_vpcs",
        ("vpcs", 0, "vpc_id"),
        VPC_ID,
    ),
    (
        "list_subnets",
        {"vpc_id": VPC_ID},
        "ec2",
        "describe_subnets",
        ("subnets", 0, "subnet_id"),
        SUBNET_ID,
    ),
    (
        "list_security_groups",
        {"vpc_id": VPC_ID},
        "ec2",
        "describe_security_groups",
        ("security_groups", 0, "group_id"),
        GROUP_ID,
    ),
    (
        "get_security_group",
        {"group_id": GROUP_ID},
        "ec2",
        "describe_security_groups",
        ("security_group", "public_ssh_allowed"),
        False,
    ),
    # EBS
    (
        "list_ebs_volumes",
        {},
        "ec2",
        "describe_volumes",
        ("volumes", 0, "volume_id"),
        VOLUME_ID,
    ),
    (
        "get_ebs_volume",
        {"volume_id": VOLUME_ID},
        "ec2",
        "describe_volumes",
        ("volume", "encrypted"),
        True,
    ),
    (
        "list_instance_volumes",
        {"instance_id": INSTANCE_ID},
        "ec2",
        "describe_volumes",
        ("volumes", 0, "volume_id"),
        VOLUME_ID,
    ),
    # S3
    (
        "list_s3_buckets",
        {},
        "s3",
        "list_buckets",
        ("buckets", 0, "bucket_name"),
        BUCKET,
    ),
    (
        "get_s3_bucket_details",
        {"bucket_name": BUCKET},
        "s3",
        "get_bucket_encryption",
        ("bucket", "encryption_algorithms"),
        ["AES256"],
    ),
    (
        "get_s3_bucket_public_access",
        {"bucket_name": BUCKET},
        "s3",
        "get_bucket_policy_status",
        ("public_access", "policy_is_public"),
        False,
    ),
    # CloudWatch
    (
        "get_ec2_cpu_utilization",
        {
            "instance_id": INSTANCE_ID,
            "lookback_minutes": 60,
        },
        "cloudwatch",
        "get_metric_data",
        ("cpu", "mean_period_average"),
        30.0,
    ),
    (
        "list_cloudwatch_alarms",
        {},
        "cloudwatch",
        "describe_alarms",
        ("alarms", 0, "alarm_name"),
        ALARM_NAME,
    ),
    (
        "get_cloudwatch_alarm",
        {"alarm_name": ALARM_NAME},
        "cloudwatch",
        "describe_alarms",
        ("alarm", "threshold"),
        80.0,
    ),
]


@pytest.mark.parametrize(
    "tool_name,arguments,service,operation,response_path,expected",
    TOOL_CASES,
    ids=[case[0] for case in TOOL_CASES],
)
async def test_aws_tool_contract(
    aws_environment,
    tool_name,
    arguments,
    service,
    operation,
    response_path,
    expected,
):
    async with Client(aws_environment.server) as client:
        result = await client.call_tool(
            tool_name,
            arguments,
        )

        assert not result.is_error
        assert result.structured_content is not None

        payload = result.structured_content

        assert payload["status"] == "ok"
        assert payload["region"] == REGION
        assert payload["error_code"] is None

        value = payload

        for key in response_path:
            value = value[key]

        assert value == expected

    aws_environment.sts.get_caller_identity.assert_called_once()

    service_client = getattr(
        aws_environment,
        service,
    )

    method = getattr(
        service_client,
        operation,
    )

    method.assert_called_once()


@pytest.mark.parametrize(
    "tool_name,arguments",
    [(case[0], case[1]) for case in TOOL_CASES],
    ids=[case[0] for case in TOOL_CASES],
)
async def test_reject_unauthorized_region(
    aws_environment,
    tool_name,
    arguments,
):
    invalid_arguments = {
        **arguments,
        "region": "eu-north-1",
    }

    async with Client(aws_environment.server) as client:
        result = await client.call_tool(
            tool_name,
            invalid_arguments,
        )

        assert not result.is_error

        payload = result.structured_content

        assert payload is not None
        assert payload["status"] == "error"
        assert payload["error_code"] == "AWS_CONFIGURATION_ERROR"

    aws_environment.manager.get_client.assert_not_called()


@pytest.mark.parametrize(
    "tool_name",
    [
        "list_ec2_instances",
        "list_s3_buckets",
        "list_cloudwatch_alarms",
    ],
)
async def test_reject_unexpected_identity(
    aws_environment,
    tool_name,
):
    aws_environment.sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": f"arn:aws:iam::{ACCOUNT}:root",
    }

    async with Client(aws_environment.server) as client:
        result = await client.call_tool(
            tool_name,
            {},
        )

        assert not result.is_error

        payload = result.structured_content

        assert payload is not None
        assert payload["status"] == "error"
        assert payload["error_code"] == "AWS_IDENTITY_MISMATCH"

    aws_environment.manager.get_client.assert_called_once_with(
        "sts",
    )

    aws_environment.ec2.describe_instances.assert_not_called()
    aws_environment.s3.list_buckets.assert_not_called()
    aws_environment.cloudwatch.describe_alarms.assert_not_called()


@pytest.mark.parametrize(
    "tool_name,arguments",
    [
        (
            "get_ec2_instance",
            {"instance_id": "invalid-instance"},
        ),
        (
            "get_s3_bucket_details",
            {"bucket_name": "invalid bucket name"},
        ),
        (
            "get_ec2_cpu_utilization",
            {
                "instance_id": INSTANCE_ID,
                "lookback_minutes": 2880,
            },
        ),
    ],
)
async def test_reject_invalid_arguments(
    aws_environment,
    tool_name,
    arguments,
):
    async with Client(aws_environment.server) as client:
        result = await client.call_tool(
            tool_name,
            arguments,
            raise_on_error=False,
        )

        assert result.is_error

    aws_environment.manager.get_client.assert_not_called()


async def test_sanitized_aws_error(aws_environment):
    aws_environment.s3.list_buckets.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDenied",
                "Message": "Sensitive internal AWS error details",
            }
        },
        "ListBuckets",
    )

    async with Client(aws_environment.server) as client:
        result = await client.call_tool(
            "list_s3_buckets",
            {},
        )

        assert not result.is_error

        payload = result.structured_content

        assert payload is not None
        assert payload["status"] == "error"
        assert payload["error_code"] == "AWS_ACCESS_DENIED"
        assert payload["message"] is not None
        assert "Sensitive internal AWS error details" not in payload["message"]


async def test_multi_tool_investigation(aws_environment):
    async with Client(aws_environment.server) as client:
        # Step 1: Discover an EC2 instance
        instances = await client.call_tool(
            "list_ec2_instances",
            {},
        )

        assert not instances.is_error
        assert instances.structured_content["status"] == "ok"

        instance_id = instances.structured_content["instances"][0]["instance_id"]

        # Step 2: Retrieve instance details
        details = await client.call_tool(
            "get_ec2_instance",
            {
                "instance_id": instance_id,
            },
        )

        assert not details.is_error
        assert details.structured_content["status"] == "ok"

        instance = details.structured_content["instance"]

        # Step 3: Inspect attached volumes
        volumes = await client.call_tool(
            "list_instance_volumes",
            {
                "instance_id": instance_id,
            },
        )

        assert not volumes.is_error
        assert volumes.structured_content["status"] == "ok"

        volume = volumes.structured_content["volumes"][0]

        assert volume["volume_id"] in instance["volume_ids"]
        assert volume["encrypted"] is True

        # Step 4: Inspect the security group
        group_id = instance["security_group_ids"][0]

        security = await client.call_tool(
            "get_security_group",
            {
                "group_id": group_id,
            },
        )

        assert not security.is_error
        assert security.structured_content["status"] == "ok"

        security_group = security.structured_content["security_group"]

        assert security_group["public_ssh_allowed"] is False

        # Step 5: Retrieve CPU metrics
        metrics = await client.call_tool(
            "get_ec2_cpu_utilization",
            {
                "instance_id": instance_id,
                "lookback_minutes": 60,
            },
        )

        assert not metrics.is_error
        assert metrics.structured_content["status"] == "ok"

        cpu = metrics.structured_content["cpu"]

        assert cpu["instance_id"] == instance_id
        assert cpu["mean_period_average"] == 30.0

    assert aws_environment.sts.get_caller_identity.call_count == 5
