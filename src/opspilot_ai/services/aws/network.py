from typing import Any

from opspilot_ai.core.config import Settings
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.errors import (
    AWSFailureCode,
    AWSIntegrationError,
    aws_error_boundary,
)
from opspilot_ai.schemas.aws.network import (
    NetworkPageQuery,
    SecurityGroupDetail,
    SecurityGroupDetailResult,
    SecurityGroupInfo,
    SecurityGroupListResult,
    SecurityGroupQuery,
    SecurityGroupRule,
    SubnetInfo,
    SubnetListResult,
    VpcInfo,
    VpcListResult,
    VpcResourceQuery,
)
from opspilot_ai.services.aws.ec2 import (
    get_verified_ec2_client,
)


def _get_name(data: dict[str, Any]) -> str | None:
    """Retrieve the resource Name tag."""

    return next(
        (tag.get("Value") for tag in data.get("Tags", []) if tag.get("Key") == "Name"),
        None,
    )


def _page_params(
    query: NetworkPageQuery,
) -> dict[str, Any]:
    """Build AWS pagination parameters."""

    params: dict[str, Any] = {
        "MaxResults": query.page_size,
    }

    if query.next_token is not None:
        params["NextToken"] = query.next_token

    if isinstance(query, VpcResourceQuery):
        if query.vpc_id is not None:
            params["Filters"] = [
                {
                    "Name": "vpc-id",
                    "Values": [query.vpc_id],
                }
            ]

    return params


def _parse_rule(
    data: dict[str, Any],
) -> SecurityGroupRule:
    """Normalize an AWS security group permission."""

    return SecurityGroupRule(
        protocol=data["IpProtocol"],
        from_port=data.get("FromPort"),
        to_port=data.get("ToPort"),
        ipv4_ranges=[item["CidrIp"] for item in data.get("IpRanges", []) if "CidrIp" in item],
        ipv6_ranges=[item["CidrIpv6"] for item in data.get("Ipv6Ranges", []) if "CidrIpv6" in item],
        referenced_group_ids=[
            item["GroupId"] for item in data.get("UserIdGroupPairs", []) if "GroupId" in item
        ],
        prefix_list_ids=[
            item["PrefixListId"] for item in data.get("PrefixListIds", []) if "PrefixListId" in item
        ],
    )


def allows_public_ssh(
    rules: list[SecurityGroupRule],
) -> bool:
    """Detect inbound rules allowing unrestricted TCP port 22."""

    for rule in rules:
        public_source = "0.0.0.0/0" in rule.ipv4_ranges or "::/0" in rule.ipv6_ranges

        if not public_source:
            continue

        if rule.protocol == "-1":
            return True

        if (
            rule.protocol in ("tcp", "6")
            and rule.from_port is not None
            and rule.to_port is not None
            and rule.from_port <= 22 <= rule.to_port
        ):
            return True

    return False


def list_vpcs(
    manager: AWSClientManager,
    settings: Settings,
    query: NetworkPageQuery,
) -> VpcListResult:
    """Retrieve one page of VPCs."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(manager, settings, region)

            response = client.describe_vpcs(**_page_params(query))

    except AWSIntegrationError as exc:
        return VpcListResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return VpcListResult(
        status="ok",
        region=region,
        next_token=response.get("NextToken"),
        vpcs=[
            VpcInfo(
                vpc_id=item["VpcId"],
                name=_get_name(item),
                cidr_block=item.get("CidrBlock"),
                state=item.get("State"),
                is_default=item.get("IsDefault", False),
            )
            for item in response.get("Vpcs", [])
        ],
    )


def list_subnets(
    manager: AWSClientManager,
    settings: Settings,
    query: VpcResourceQuery,
) -> SubnetListResult:
    """Retrieve one page of subnets."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(manager, settings, region)

            response = client.describe_subnets(**_page_params(query))

    except AWSIntegrationError as exc:
        return SubnetListResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return SubnetListResult(
        status="ok",
        region=region,
        next_token=response.get("NextToken"),
        subnets=[
            SubnetInfo(
                subnet_id=item["SubnetId"],
                name=_get_name(item),
                vpc_id=item["VpcId"],
                cidr_block=item.get("CidrBlock"),
                availability_zone=item.get("AvailabilityZone"),
                available_ip_count=item.get("AvailableIpAddressCount"),
                map_public_ip_on_launch=item.get("MapPublicIpOnLaunch", False),
                state=item.get("State"),
            )
            for item in response.get("Subnets", [])
        ],
    )


def list_security_groups(
    manager: AWSClientManager,
    settings: Settings,
    query: VpcResourceQuery,
) -> SecurityGroupListResult:
    """Retrieve one compact page of security groups."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(manager, settings, region)

            response = client.describe_security_groups(**_page_params(query))

    except AWSIntegrationError as exc:
        return SecurityGroupListResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return SecurityGroupListResult(
        status="ok",
        region=region,
        next_token=response.get("NextToken"),
        security_groups=[
            SecurityGroupInfo(
                group_id=item["GroupId"],
                group_name=item["GroupName"],
                vpc_id=item.get("VpcId"),
            )
            for item in response.get("SecurityGroups", [])
        ],
    )


def get_security_group(
    manager: AWSClientManager,
    settings: Settings,
    query: SecurityGroupQuery,
) -> SecurityGroupDetailResult:
    """Inspect the rules of a specific security group."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(manager, settings, region)

            response = client.describe_security_groups(
                GroupIds=[query.group_id],
            )

            group = next(
                (
                    item
                    for item in response.get("SecurityGroups", [])
                    if item["GroupId"] == query.group_id
                ),
                None,
            )

            if group is None:
                raise AWSIntegrationError(AWSFailureCode.RESOURCE_NOT_FOUND)

    except AWSIntegrationError as exc:
        return SecurityGroupDetailResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    inbound_rules = [_parse_rule(rule) for rule in group.get("IpPermissions", [])]

    outbound_rules = [_parse_rule(rule) for rule in group.get("IpPermissionsEgress", [])]

    return SecurityGroupDetailResult(
        status="ok",
        region=region,
        security_group=SecurityGroupDetail(
            group_id=group["GroupId"],
            group_name=group["GroupName"],
            vpc_id=group.get("VpcId"),
            inbound_rules=inbound_rules,
            outbound_rules=outbound_rules,
            public_ssh_allowed=allows_public_ssh(inbound_rules),
        ),
    )
