from fastmcp import Context

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ec2 import (
    EC2DetailResult,
    EC2InstanceQuery,
    EC2ListQuery,
    EC2ListResult,
    EC2State,
    EC2StatusResult,
    InstanceId,
    PageSize,
    PageToken,
)
from opspilot_ai.services.aws.ec2 import (
    get_instance,
    get_instance_status,
    list_instances,
)


def list_ec2_instances(
    ctx: Context,
    region: AWSRegion | None = None,
    state: EC2State | None = None,
    page_size: PageSize = 50,
    next_token: PageToken | None = None,
) -> EC2ListResult:
    """List EC2 instances in an allowed AWS region.

    Optionally filter by lifecycle state. Use the returned
    next_token to retrieve another page with the same filters.
    """

    settings = ctx.lifespan_context["settings"]
    manager = ctx.lifespan_context["aws_manager"]

    query = EC2ListQuery(
        region=region,
        state=state,
        page_size=page_size,
        next_token=next_token,
    )

    return list_instances(
        manager=manager,
        settings=settings,
        query=query,
    )


def get_ec2_instance(
    ctx: Context,
    instance_id: InstanceId,
    region: AWSRegion | None = None,
) -> EC2DetailResult:
    """Retrieve configuration details for one EC2 instance."""

    settings = ctx.lifespan_context["settings"]
    manager = ctx.lifespan_context["aws_manager"]

    return get_instance(
        manager=manager,
        settings=settings,
        query=EC2InstanceQuery(
            instance_id=instance_id,
            region=region,
        ),
    )


def get_ec2_instance_status(
    ctx: Context,
    instance_id: InstanceId,
    region: AWSRegion | None = None,
) -> EC2StatusResult:
    """Retrieve AWS system, instance and EBS health checks."""

    settings = ctx.lifespan_context["settings"]
    manager = ctx.lifespan_context["aws_manager"]

    return get_instance_status(
        manager=manager,
        settings=settings,
        query=EC2InstanceQuery(
            instance_id=instance_id,
            region=region,
        ),
    )
