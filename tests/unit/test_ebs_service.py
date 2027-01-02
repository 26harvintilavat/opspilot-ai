from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from pydantic import ValidationError

from opspilot_ai.core.config import Settings
from opspilot_ai.schemas.aws.ebs import (
    EBSListQuery,
    EBSVolumeQuery,
)
from opspilot_ai.services.aws.ebs import (
    get_volume,
    list_volumes,
)

ACCOUNT = "123456789012"
ARN = f"arn:aws:iam::{ACCOUNT}:user/opspilot-dev"
REGION = "eu-central-1"

VOLUME_ID = "vol-1234567890abcdef0"
INSTANCE_ID = "i-1234567890abcdef0"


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


def sample_volume():
    return {
        "VolumeId": VOLUME_ID,
        "Size": 20,
        "VolumeType": "gp3",
        "State": "in-use",
        "Encrypted": True,
        "AvailabilityZone": "eu-central-1a",
        "Iops": 3000,
        "Throughput": 125,
        "Tags": [
            {
                "Key": "Name",
                "Value": "test-volume",
            }
        ],
        "Attachments": [
            {
                "InstanceId": INSTANCE_ID,
                "Device": "/dev/xvda",
                "State": "attached",
                "DeleteOnTermination": True,
            }
        ],
    }


def test_list_volumes(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [sample_volume()],
    }

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(),
    )

    assert result.status == "ok"
    assert len(result.volumes) == 1

    volume = result.volumes[0]

    assert volume.volume_id == VOLUME_ID
    assert volume.name == "test-volume"
    assert volume.size_gib == 20
    assert volume.volume_type == "gp3"
    assert volume.encrypted is True
    assert volume.iops == 3000
    assert volume.throughput_mibps == 125
    assert volume.attachments[0].instance_id == INSTANCE_ID
    assert volume.attachments[0].delete_on_termination is True

    ec2.describe_volumes.assert_called_once_with(
        MaxResults=50,
    )


def test_list_available_volumes(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [],
    }

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(state="available"),
    )

    assert result.status == "ok"

    ec2.describe_volumes.assert_called_once_with(
        MaxResults=50,
        Filters=[
            {
                "Name": "status",
                "Values": ["available"],
            }
        ],
    )


@pytest.mark.parametrize(
    "encrypted,expected_value",
    [
        (True, "true"),
        (False, "false"),
    ],
)
def test_encryption_filter(
    aws_setup,
    encrypted,
    expected_value,
):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [],
    }

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(encrypted=encrypted),
    )

    assert result.status == "ok"

    ec2.describe_volumes.assert_called_once_with(
        MaxResults=50,
        Filters=[
            {
                "Name": "encrypted",
                "Values": [expected_value],
            }
        ],
    )


def test_combined_filters_and_pagination(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [],
        "NextToken": "next-page",
    }

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(
            state="available",
            encrypted=False,
            page_size=10,
            next_token="previous-page",
        ),
    )

    assert result.status == "ok"
    assert result.next_token == "next-page"

    ec2.describe_volumes.assert_called_once_with(
        MaxResults=10,
        Filters=[
            {
                "Name": "status",
                "Values": ["available"],
            },
            {
                "Name": "encrypted",
                "Values": ["false"],
            },
        ],
        NextToken="previous-page",
    )


def test_list_instance_volumes(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [sample_volume()],
    }

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "ok"
    assert result.volumes[0].volume_id == VOLUME_ID

    ec2.describe_volumes.assert_called_once_with(
        MaxResults=50,
        Filters=[
            {
                "Name": "attachment.instance-id",
                "Values": [INSTANCE_ID],
            }
        ],
    )


def test_get_volume(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [sample_volume()],
    }

    result = get_volume(
        manager,
        settings,
        EBSVolumeQuery(volume_id=VOLUME_ID),
    )

    assert result.status == "ok"
    assert result.volume is not None
    assert result.volume.volume_id == VOLUME_ID

    ec2.describe_volumes.assert_called_once_with(
        VolumeIds=[VOLUME_ID],
    )


def test_unattached_volume(aws_setup):
    manager, settings, _, ec2 = aws_setup

    volume = sample_volume()
    volume["State"] = "available"
    volume["Attachments"] = []

    ec2.describe_volumes.return_value = {
        "Volumes": [volume],
    }

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(state="available"),
    )

    assert result.status == "ok"
    assert result.volumes[0].state == "available"
    assert result.volumes[0].attachments == []


def test_multiple_attachments(aws_setup):
    manager, settings, _, ec2 = aws_setup

    volume = sample_volume()

    volume["VolumeType"] = "io2"
    volume["MultiAttachEnabled"] = True
    volume["Attachments"].append(
        {
            "InstanceId": "i-1234567890abcdef1",
            "Device": "/dev/sdf",
            "State": "attached",
        }
    )

    ec2.describe_volumes.return_value = {
        "Volumes": [volume],
    }

    result = get_volume(
        manager,
        settings,
        EBSVolumeQuery(volume_id=VOLUME_ID),
    )

    assert result.volume is not None
    assert result.volume.multi_attach_enabled is True
    assert len(result.volume.attachments) == 2


def test_missing_optional_information(aws_setup):
    manager, settings, _, ec2 = aws_setup

    volume = sample_volume()
    volume.pop("Encrypted")
    volume.pop("Throughput")

    ec2.describe_volumes.return_value = {
        "Volumes": [volume],
    }

    result = get_volume(
        manager,
        settings,
        EBSVolumeQuery(volume_id=VOLUME_ID),
    )

    assert result.volume is not None
    assert result.volume.encrypted is None
    assert result.volume.throughput_mibps is None


def test_empty_volume_list(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [],
    }

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(),
    )

    assert result.status == "ok"
    assert result.volumes == []
    assert result.next_token is None


def test_volume_not_found(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.return_value = {
        "Volumes": [],
    }

    result = get_volume(
        manager,
        settings,
        EBSVolumeQuery(volume_id=VOLUME_ID),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_RESOURCE_NOT_FOUND"
    assert result.volume is None


def test_aws_volume_not_found(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.side_effect = ClientError(
        {
            "Error": {
                "Code": "InvalidVolume.NotFound",
                "Message": "Internal AWS details",
            }
        },
        "DescribeVolumes",
    )

    result = get_volume(
        manager,
        settings,
        EBSVolumeQuery(volume_id=VOLUME_ID),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_RESOURCE_NOT_FOUND"


@pytest.mark.parametrize(
    "service,query",
    [
        (list_volumes, EBSListQuery()),
        (
            get_volume,
            EBSVolumeQuery(volume_id=VOLUME_ID),
        ),
    ],
)
def test_root_identity_rejected(
    aws_setup,
    service,
    query,
):
    manager, settings, sts, ec2 = aws_setup

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": f"arn:aws:iam::{ACCOUNT}:root",
    }

    result = service(manager, settings, query)

    assert result.status == "error"
    assert result.error_code == "AWS_IDENTITY_MISMATCH"

    ec2.describe_volumes.assert_not_called()
    manager.get_client.assert_called_once_with("sts")


def test_disallowed_region(aws_setup):
    manager, settings, _, ec2 = aws_setup

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(region="us-east-1"),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_CONFIGURATION_ERROR"

    manager.get_client.assert_not_called()
    ec2.describe_volumes.assert_not_called()


def test_access_denied(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_volumes.side_effect = ClientError(
        {
            "Error": {
                "Code": "UnauthorizedOperation",
                "Message": "Internal AWS details",
            }
        },
        "DescribeVolumes",
    )

    result = list_volumes(
        manager,
        settings,
        EBSListQuery(),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_ACCESS_DENIED"
    assert result.message == ("AWS denied access. Check IAM permissions.")


def test_invalid_volume_id():
    with pytest.raises(ValidationError):
        EBSVolumeQuery(volume_id="invalid")


def test_invalid_instance_id():
    with pytest.raises(ValidationError):
        EBSListQuery(instance_id="invalid")


def test_invalid_volume_state():
    with pytest.raises(ValidationError):
        EBSListQuery(state="unknown")


@pytest.mark.parametrize("page_size", [0, 4, 101])
def test_invalid_page_size(page_size):
    with pytest.raises(ValidationError):
        EBSListQuery(page_size=page_size)
