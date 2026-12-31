from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ec2 import (
    EC2Result,
    PageSize,
    PageToken,
)

VpcId = Annotated[
    str,
    StringConstraints(
        pattern=r"^vpc-(?:[0-9a-f]{8}|[0-9a-f]{17})$",
    ),
]

SecurityGroupId = Annotated[
    str,
    StringConstraints(
        pattern=r"^sg-(?:[0-9a-f]{8}|[0-9a-f]{17})$",
    ),
]


class NetworkPageQuery(BaseModel):
    region: AWSRegion | None = None
    page_size: PageSize = 50
    next_token: PageToken | None = None


class VpcResourceQuery(NetworkPageQuery):
    vpc_id: VpcId | None = None


class SecurityGroupQuery(BaseModel):
    group_id: SecurityGroupId
    region: AWSRegion | None = None


class VpcInfo(BaseModel):
    vpc_id: str
    name: str | None = None
    cidr_block: str | None = None
    state: str | None = None
    is_default: bool = False


class SubnetInfo(BaseModel):
    subnet_id: str
    name: str | None = None
    vpc_id: str
    cidr_block: str | None = None
    availability_zone: str | None = None
    available_ip_count: int | None = None
    map_public_ip_on_launch: bool = False
    state: str | None = None


class SecurityGroupRule(BaseModel):
    protocol: str
    from_port: int | None = None
    to_port: int | None = None

    ipv4_ranges: list[str] = Field(default_factory=list)
    ipv6_ranges: list[str] = Field(default_factory=list)
    referenced_group_ids: list[str] = Field(default_factory=list)
    prefix_list_ids: list[str] = Field(default_factory=list)


class SecurityGroupInfo(BaseModel):
    group_id: str
    group_name: str
    vpc_id: str | None = None


class SecurityGroupDetail(SecurityGroupInfo):
    inbound_rules: list[SecurityGroupRule] = Field(default_factory=list)
    outbound_rules: list[SecurityGroupRule] = Field(default_factory=list)
    public_ssh_allowed: bool


class NetworkPageResult(EC2Result):
    next_token: str | None = None


class VpcListResult(NetworkPageResult):
    vpcs: list[VpcInfo] = Field(default_factory=list)


class SubnetListResult(NetworkPageResult):
    subnets: list[SubnetInfo] = Field(default_factory=list)


class SecurityGroupListResult(NetworkPageResult):
    security_groups: list[SecurityGroupInfo] = Field(default_factory=list)


class SecurityGroupDetailResult(EC2Result):
    security_group: SecurityGroupDetail | None = None
