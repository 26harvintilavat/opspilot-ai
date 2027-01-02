from fastmcp import Context

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ebs import (
    EBSDetailResult,
    EBSListQuery,
    EBSListResult,
    EBSVolumeQuery,
    VolumeId,
    VolumeState,
)
from opspilot_ai.schemas.aws.ec2 import (
    InstanceId,
    PageSize,
    PageToken,
)
from opspilot_ai.services.aws import ebs


def list_ebs_volumes(
    ctx: Context,
    region: AWSRegion | None = None,
    state: VolumeState | None = None,
    encrypted: bool | None = None,
    page_size: PageSize = 50,
    next_token: PageToken | None = None,
) -> EBSListResult:
    """List EBS volumes with optional state and encryption filters.

    Use the returned next_token with the same filters
    to retrieve additional pages.
    """

    return ebs.list_volumes(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=EBSListQuery(
            region=region,
            state=state,
            encrypted=encrypted,
            page_size=page_size,
            next_token=next_token,
        ),
    )


def get_ebs_volume(
    ctx: Context,
    volume_id: VolumeId,
    region: AWSRegion | None = None,
) -> EBSDetailResult:
    """Retrieve configuration and attachments of an EBS volume."""

    return ebs.get_volume(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=EBSVolumeQuery(
            volume_id=volume_id,
            region=region,
        ),
    )


def list_instance_volumes(
    ctx: Context,
    instance_id: InstanceId,
    region: AWSRegion | None = None,
    page_size: PageSize = 50,
    next_token: PageToken | None = None,
) -> EBSListResult:
    """List EBS volumes associated with an instance, one page at a time."""

    return ebs.list_volumes(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=EBSListQuery(
            region=region,
            instance_id=instance_id,
            page_size=page_size,
            next_token=next_token,
        ),
    )
