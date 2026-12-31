from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from pydantic import ValidationError

from opspilot_ai.core.config import Settings
from opspilot_ai.schemas.aws.network import (
    NetworkPageQuery,
    SecurityGroupQuery,
    SecurityGroupRule,
    VpcResourceQuery,
)
from opspilot_ai.services.aws.network import (
    allows_public_ssh,
    get_security_group,
    list_security_groups,
    list_subnets,
    list_vpcs,
)

ACCOUNT = "123456789012"
ARN = f"arn:aws:iam::{ACCOUNT}:user/opspilot-dev"
REGION = "eu-central-1"

VPC_ID = "vpc-1234567890abcdef0"
SUBNET_ID = "subnet-1234567890abcdef0"
GROUP_ID = "sg-1234567890abcdef0"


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


def test_list_vpcs(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_vpcs.return_value = {
        "Vpcs": [
            {
                "VpcId": VPC_ID,
                "CidrBlock": "10.0.0.0/16",
                "State": "available",
                "IsDefault": False,
                "Tags": [
                    {
                        "Key": "Name",
                        "Value": "test-vpc",
                    }
                ],
            }
        ],
        "NextToken": "next-page",
    }

    result = list_vpcs(
        manager,
        settings,
        NetworkPageQuery(page_size=10),
    )

    assert result.status == "ok"
    assert result.next_token == "next-page"
    assert result.vpcs[0].vpc_id == VPC_ID
    assert result.vpcs[0].name == "test-vpc"

    ec2.describe_vpcs.assert_called_once_with(
        MaxResults=10,
    )


def test_list_subnets_filtered_by_vpc(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_subnets.return_value = {
        "Subnets": [
            {
                "SubnetId": SUBNET_ID,
                "VpcId": VPC_ID,
                "CidrBlock": "10.0.1.0/24",
                "AvailabilityZone": "eu-central-1a",
                "AvailableIpAddressCount": 200,
            }
        ]
    }

    result = list_subnets(
        manager,
        settings,
        VpcResourceQuery(
            vpc_id=VPC_ID,
            page_size=10,
            next_token="previous-page",
        ),
    )

    assert result.status == "ok"
    assert result.subnets[0].subnet_id == SUBNET_ID
    assert result.subnets[0].vpc_id == VPC_ID

    ec2.describe_subnets.assert_called_once_with(
        MaxResults=10,
        NextToken="previous-page",
        Filters=[
            {
                "Name": "vpc-id",
                "Values": [VPC_ID],
            }
        ],
    )


def sample_security_group():
    return {
        "GroupId": GROUP_ID,
        "GroupName": "test-sg",
        "VpcId": VPC_ID,
        "IpPermissions": [
            {
                "IpProtocol": "tcp",
                "FromPort": 22,
                "ToPort": 22,
                "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
            }
        ],
        "IpPermissionsEgress": [
            {
                "IpProtocol": "-1",
                "IpRanges": [{"CidrIp": "0.0.0.0/0"}],
            }
        ],
    }


def test_list_security_groups(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_security_groups.return_value = {
        "SecurityGroups": [sample_security_group()],
    }

    result = list_security_groups(
        manager,
        settings,
        VpcResourceQuery(vpc_id=VPC_ID),
    )

    assert result.status == "ok"
    assert result.security_groups[0].group_id == GROUP_ID
    assert result.security_groups[0].vpc_id == VPC_ID

    ec2.describe_security_groups.assert_called_once_with(
        MaxResults=50,
        Filters=[
            {
                "Name": "vpc-id",
                "Values": [VPC_ID],
            }
        ],
    )


def test_get_security_group(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_security_groups.return_value = {
        "SecurityGroups": [sample_security_group()],
    }

    result = get_security_group(
        manager,
        settings,
        SecurityGroupQuery(group_id=GROUP_ID),
    )

    assert result.status == "ok"
    assert result.security_group is not None
    assert result.security_group.public_ssh_allowed
    assert len(result.security_group.inbound_rules) == 1
    assert len(result.security_group.outbound_rules) == 1

    ec2.describe_security_groups.assert_called_once_with(
        GroupIds=[GROUP_ID],
    )


@pytest.mark.parametrize(
    "protocol,start,end,ipv4,ipv6,expected",
    [
        ("tcp", 22, 22, ["0.0.0.0/0"], [], True),
        ("tcp", 20, 30, ["0.0.0.0/0"], [], True),
        ("-1", None, None, ["0.0.0.0/0"], [], True),
        ("tcp", 22, 22, [], ["::/0"], True),
        ("tcp", 22, 22, ["10.0.0.0/24"], [], False),
        ("tcp", 443, 443, ["0.0.0.0/0"], [], False),
        ("udp", 22, 22, ["0.0.0.0/0"], [], False),
        ("6", 22, 22, ["0.0.0.0/0"], [], True),
    ],
)
def test_public_ssh_detection(protocol, start, end, ipv4, ipv6, expected):
    rule = SecurityGroupRule(
        protocol=protocol,
        from_port=start,
        to_port=end,
        ipv4_ranges=ipv4,
        ipv6_ranges=ipv6,
    )

    assert allows_public_ssh([rule]) is expected


def test_outbound_only_public_ssh(aws_setup):
    manager, settings, _, ec2 = aws_setup

    group = sample_security_group()
    group["IpPermissions"] = []

    ec2.describe_security_groups.return_value = {
        "SecurityGroups": [group],
    }

    result = get_security_group(
        manager,
        settings,
        SecurityGroupQuery(group_id=GROUP_ID),
    )

    assert result.security_group is not None
    assert not result.security_group.public_ssh_allowed


def test_security_group_not_found(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_security_groups.return_value = {
        "SecurityGroups": [],
    }

    result = get_security_group(
        manager,
        settings,
        SecurityGroupQuery(group_id=GROUP_ID),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_RESOURCE_NOT_FOUND"


@pytest.mark.parametrize(
    "service,query,operation",
    [
        (
            list_vpcs,
            NetworkPageQuery(),
            "describe_vpcs",
        ),
        (
            list_subnets,
            VpcResourceQuery(),
            "describe_subnets",
        ),
        (
            list_security_groups,
            VpcResourceQuery(),
            "describe_security_groups",
        ),
        (
            get_security_group,
            SecurityGroupQuery(group_id=GROUP_ID),
            "describe_security_groups",
        ),
    ],
)
def test_root_identity_rejected(aws_setup, service, query, operation):
    manager, settings, sts, ec2 = aws_setup

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": f"arn:aws:iam::{ACCOUNT}:root",
    }

    result = service(manager, settings, query)

    assert result.status == "error"
    assert result.error_code == "AWS_IDENTITY_MISMATCH"

    getattr(ec2, operation).assert_not_called()
    manager.get_client.assert_called_once_with("sts")


def test_disallowed_region(aws_setup):
    manager, settings, _, ec2 = aws_setup

    result = list_vpcs(
        manager,
        settings,
        NetworkPageQuery(region="us-east-1"),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_CONFIGURATION_ERROR"

    manager.get_client.assert_not_called()
    ec2.describe_vpcs.assert_not_called()


def test_access_denied(aws_setup):
    manager, settings, _, ec2 = aws_setup

    ec2.describe_vpcs.side_effect = ClientError(
        {
            "Error": {
                "Code": "UnauthorizedOperation",
                "Message": "Internal AWS details",
            }
        },
        "DescribeVpcs",
    )

    result = list_vpcs(manager, settings, NetworkPageQuery())

    assert result.status == "error"
    assert result.error_code == "AWS_ACCESS_DENIED"


def test_invalid_vpc_id():
    with pytest.raises(ValidationError):
        VpcResourceQuery(vpc_id="invalid")


def test_invalid_security_group_id():
    with pytest.raises(ValidationError):
        SecurityGroupQuery(group_id="invalid")
