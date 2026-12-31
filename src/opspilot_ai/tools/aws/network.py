from fastmcp import Context

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ec2 import (
    PageSize,
    PageToken,
)
from opspilot_ai.schemas.aws.network import (
    NetworkPageQuery,
    SecurityGroupDetailResult,
    SecurityGroupId,
    SecurityGroupListResult,
    SecurityGroupQuery,
    SubnetListResult,
    VpcId,
    VpcListResult,
    VpcResourceQuery,
)
from opspilot_ai.services.aws import network


def list_vpcs(
    ctx: Context,
    region: AWSRegion | None = None,
    page_size: PageSize = 50,
    next_token: PageToken | None = None,
) -> VpcListResult:
    """List VPCs in an allowed AWS region, one page at a time."""

    return network.list_vpcs(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=NetworkPageQuery(
            region=region,
            page_size=page_size,
            next_token=next_token,
        ),
    )


def list_subnets(
    ctx: Context,
    region: AWSRegion | None = None,
    vpc_id: VpcId | None = None,
    page_size: PageSize = 50,
    next_token: PageToken | None = None,
) -> SubnetListResult:
    """List subnets, optionally filtered by VPC ID."""

    return network.list_subnets(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=VpcResourceQuery(
            region=region,
            vpc_id=vpc_id,
            page_size=page_size,
            next_token=next_token,
        ),
    )


def list_security_groups(
    ctx: Context,
    region: AWSRegion | None = None,
    vpc_id: VpcId | None = None,
    page_size: PageSize = 50,
    next_token: PageToken | None = None,
) -> SecurityGroupListResult:
    """List security groups, optionally filtered by VPC ID."""

    return network.list_security_groups(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=VpcResourceQuery(
            region=region,
            vpc_id=vpc_id,
            page_size=page_size,
            next_token=next_token,
        ),
    )


def get_security_group(
    ctx: Context,
    group_id: SecurityGroupId,
    region: AWSRegion | None = None,
) -> SecurityGroupDetailResult:
    """Inspect inbound and outbound rules, including unrestricted SSH."""

    return network.get_security_group(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=SecurityGroupQuery(
            group_id=group_id,
            region=region,
        ),
    )
