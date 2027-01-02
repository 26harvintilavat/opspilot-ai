from fastmcp import Context

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.cloudwatch import (
    AlarmDetailQuery,
    AlarmDetailResult,
    AlarmListQuery,
    AlarmListResult,
    AlarmName,
    AlarmState,
    CPUUtilizationQuery,
    CPUUtilizationResult,
    LookbackMinutes,
)
from opspilot_ai.schemas.aws.ec2 import (
    InstanceId,
    PageSize,
    PageToken,
)
from opspilot_ai.services.aws import cloudwatch


def get_ec2_cpu_utilization(
    ctx: Context,
    instance_id: InstanceId,
    region: AWSRegion | None = None,
    lookback_minutes: LookbackMinutes = 60,
) -> CPUUtilizationResult:
    """Retrieve historical EC2 CPU utilization.

    Returns five-minute averages for up to 24 hours.
    Missing metric data does not represent zero CPU usage.
    """

    return cloudwatch.get_cpu_utilization(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=CPUUtilizationQuery(
            instance_id=instance_id,
            region=region,
            lookback_minutes=lookback_minutes,
        ),
    )


def list_cloudwatch_alarms(
    ctx: Context,
    region: AWSRegion | None = None,
    state: AlarmState | None = None,
    page_size: PageSize = 50,
    next_token: PageToken | None = None,
) -> AlarmListResult:
    """List CloudWatch metric and composite alarms.

    Optionally filter by state. Use next_token with the
    same region and filters to retrieve additional pages.
    """

    return cloudwatch.list_alarms(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=AlarmListQuery(
            region=region,
            state=state,
            page_size=page_size,
            next_token=next_token,
        ),
    )


def get_cloudwatch_alarm(
    ctx: Context,
    alarm_name: AlarmName,
    region: AWSRegion | None = None,
) -> AlarmDetailResult:
    """Retrieve selected configuration and state of a CloudWatch alarm.

    Does not create, modify, disable or delete alarms.
    """

    return cloudwatch.get_alarm(
        manager=ctx.lifespan_context["aws_manager"],
        settings=ctx.lifespan_context["settings"],
        query=AlarmDetailQuery(
            alarm_name=alarm_name,
            region=region,
        ),
    )
