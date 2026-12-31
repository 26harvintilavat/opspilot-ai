from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from pydantic import ValidationError

from opspilot_ai.core.config import Settings
from opspilot_ai.schemas.aws.ec2 import (
    EC2InstanceQuery,
    EC2ListQuery,
)
from opspilot_ai.services.aws.ec2 import (
    get_instance,
    get_instance_status,
    list_instances,
)

ACCOUNT = "123456789012"
ARN = f"arn:aws:iam::{ACCOUNT}:user/opspilot-dev"
INSTANCE_ID = "i-1234567890abcdef0"
REGION = "eu-central-1"


@pytest.fixture
def aws_setup():
    settings = Settings(
        aws_region=REGION,
        aws_allowed_regions=(REGION,),
        aws_expected_principal_arn=ARN,
        _env_file=None,
    )

    manager = MagicMock()
    sts = MagicMock()
    ec2 = MagicMock()

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": ARN,
    }

    def get_client(service_name, region=None):
        assert region in (None, REGION)

        return {
            "sts": sts,
            "ec2": ec2,
        }[service_name]

    manager.get_client.side_effect = get_client

    return manager, settings, sts, ec2


def sample_instance():
    return {
        "InstanceId": INSTANCE_ID,
        "InstanceType": "t3.micro",
        "State": {"Name": "running"},
        "Placement": {
            "AvailabilityZone": "eu-central-1a",
        },
        "Tags": [{"Key": "Name", "Value": "test-server"}],
        "BlockDeviceMappings": [{"Ebs": {"VolumeId": "vol-1234567890abcdef0"}}],
        "VpcId": "vpc-1234567890abcdef0",
        "SubnetId": "subnet-1234567890abcdef0",
        "SecurityGroups": [
            {
                "GroupId": "sg-1234567890abcdef0",
            }
        ],
    }


def test_list_instances(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_instances.return_value = {"Reservations": [{"Instances": [sample_instance()]}]}

    result = list_instances(manager, settings, EC2ListQuery())

    assert result.status == "ok"
    assert len(result.instances) == 1
    assert result.instances[0].name == "test-server"
    assert result.instances[0].state == "running"
    assert result.instances[0].volume_ids == ["vol-1234567890abcdef0"]
    assert result.instances[0].vpc_id == ("vpc-1234567890abcdef0")

    assert result.instances[0].subnet_id == ("subnet-1234567890abcdef0")

    assert result.instances[0].security_group_ids == ["sg-1234567890abcdef0"]


def test_list_instances_with_pagination(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_instances.return_value = {
        "Reservations": [],
        "NextToken": "next-page",
    }

    result = list_instances(
        manager,
        settings,
        EC2ListQuery(
            state="running",
            page_size=10,
            next_token="previous-page",
        ),
    )

    assert result.status == "ok"
    assert result.next_token == "next-page"

    ec2.describe_instances.assert_called_once_with(
        MaxResults=10,
        Filters=[
            {
                "Name": "instance-state-name",
                "Values": ["running"],
            }
        ],
        NextToken="previous-page",
    )


def test_empty_instance_list(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_instances.return_value = {
        "Reservations": [],
    }

    result = list_instances(manager, settings, EC2ListQuery())

    assert result.status == "ok"
    assert result.instances == []
    assert result.next_token is None


def test_get_instance(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_instances.return_value = {"Reservations": [{"Instances": [sample_instance()]}]}

    result = get_instance(
        manager,
        settings,
        EC2InstanceQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "ok"
    assert result.instance is not None
    assert result.instance.instance_id == INSTANCE_ID

    ec2.describe_instances.assert_called_once_with(
        InstanceIds=[INSTANCE_ID],
    )


def test_instance_health(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_instance_status.return_value = {
        "InstanceStatuses": [
            {
                "InstanceId": INSTANCE_ID,
                "InstanceState": {"Name": "running"},
                "SystemStatus": {"Status": "ok"},
                "InstanceStatus": {"Status": "impaired"},
            }
        ]
    }

    result = get_instance_status(
        manager,
        settings,
        EC2InstanceQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "ok"
    assert result.health is not None
    assert result.health.instance_status == "impaired"
    assert result.health.state == "running"

    ec2.describe_instance_status.assert_called_once_with(
        InstanceIds=[INSTANCE_ID],
        IncludeAllInstances=True,
    )


def test_instance_health_unavailable(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_instance_status.return_value = {
        "InstanceStatuses": [],
    }

    result = get_instance_status(
        manager,
        settings,
        EC2InstanceQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "ok"
    assert result.health is not None
    assert not result.health.available
    assert result.health.instance_status is None


def test_root_identity_rejected(aws_setup):
    manager, settings, sts, ec2 = aws_setup

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": f"arn:aws:iam::{ACCOUNT}:root",
    }

    result = list_instances(manager, settings, EC2ListQuery())

    assert result.status == "error"
    assert result.error_code == "AWS_IDENTITY_MISMATCH"
    ec2.describe_instances.assert_not_called()
    manager.get_client.assert_called_once_with("sts")


def test_missing_identity_rejected(aws_setup):
    manager, settings, _, ec2 = aws_setup

    settings = settings.model_copy(update={"aws_expected_principal_arn": None})

    result = list_instances(manager, settings, EC2ListQuery())

    assert result.error_code == "AWS_IDENTITY_NOT_CONFIGURED"
    manager.get_client.assert_not_called()
    ec2.describe_instances.assert_not_called()


def test_disallowed_region(aws_setup):
    manager, settings, _, ec2 = aws_setup

    result = list_instances(
        manager,
        settings,
        EC2ListQuery(region="us-east-1"),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_CONFIGURATION_ERROR"

    manager.get_client.assert_not_called()
    ec2.describe_instances.assert_not_called()


def test_access_denied(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_instances.side_effect = ClientError(
        {
            "Error": {
                "Code": "UnauthorizedOperation",
                "Message": "Internal AWS error detail",
            }
        },
        "DescribeInstances",
    )

    result = list_instances(manager, settings, EC2ListQuery())

    assert result.status == "error"
    assert result.error_code == "AWS_ACCESS_DENIED"
    assert result.message == ("AWS denied access. Check IAM permissions.")


def test_invalid_instance_id():
    with pytest.raises(ValidationError):
        EC2InstanceQuery(instance_id="invalid")


@pytest.mark.parametrize("page_size", [0, 4, 101])
def test_invalid_page_size(page_size):
    with pytest.raises(ValidationError):
        EC2ListQuery(page_size=page_size)
