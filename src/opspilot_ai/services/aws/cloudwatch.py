from datetime import UTC, datetime, timedelta
from statistics import mean
from typing import Any

from botocore.client import BaseClient

from opspilot_ai.core.config import Settings
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.errors import (
    AWSFailureCode,
    AWSIntegrationError,
    aws_error_boundary,
)
from opspilot_ai.schemas.aws.cloudwatch import (
    AlarmDetailQuery,
    AlarmDetailResult,
    AlarmInfo,
    AlarmListQuery,
    AlarmListResult,
    AlarmType,
    CPUDataPoint,
    CPUUtilizationInfo,
    CPUUtilizationQuery,
    CPUUtilizationResult,
    MetricDataStatus,
)
from opspilot_ai.services.aws.sts import require_verified_identity

CPU_PERIOD = 300
ALARM_TYPES = ["MetricAlarm", "CompositeAlarm"]


def _get_verified_client(
    manager: AWSClientManager,
    settings: Settings,
    region: str,
) -> BaseClient:
    """Validate region and identity before accessing CloudWatch."""

    if region not in settings.aws_allowed_regions:
        raise AWSIntegrationError(AWSFailureCode.CONFIGURATION_ERROR)

    require_verified_identity(manager, settings)

    return manager.get_client("cloudwatch", region)


def _get_time_window(
    lookback_minutes: int,
) -> tuple[datetime, datetime]:
    """Build a UTC time window aligned to five-minute intervals."""

    now = datetime.now(UTC)

    end_time = now.replace(
        minute=(now.minute // 5) * 5,
        second=0,
        microsecond=0,
    )

    start_time = end_time - timedelta(minutes=lookback_minutes)

    return start_time, end_time


def _parse_cpu_points(
    response: dict[str, Any],
) -> tuple[list[CPUDataPoint], MetricDataStatus]:
    """Parse CloudWatch data and preserve missing-data semantics."""

    results = [item for item in response.get("MetricDataResults", []) if item.get("Id") == "cpu"]

    if len(results) != 1:
        raise AWSIntegrationError(AWSFailureCode.SDK_ERROR)

    metric = results[0]
    status = metric.get("StatusCode")

    if status == "Forbidden":
        raise AWSIntegrationError(AWSFailureCode.ACCESS_DENIED)

    if status not in {"Complete", "PartialData"}:
        raise AWSIntegrationError(AWSFailureCode.SDK_ERROR)

    timestamps = metric.get("Timestamps", [])
    values = metric.get("Values", [])

    if len(timestamps) != len(values):
        raise AWSIntegrationError(AWSFailureCode.SDK_ERROR)

    points = [
        CPUDataPoint(
            timestamp=timestamp,
            average=value,
        )
        for timestamp, value in zip(
            timestamps,
            values,
            strict=True,
        )
    ]

    points.sort(key=lambda point: point.timestamp)

    if status == "PartialData" or response.get("NextToken"):
        return points, "partial"

    if not points:
        return points, "no_data"

    return points, "complete"


def get_cpu_utilization(
    manager: AWSClientManager,
    settings: Settings,
    query: CPUUtilizationQuery,
) -> CPUUtilizationResult:
    """Retrieve bounded EC2 CPU utilization history."""

    region = query.region or settings.aws_region

    start_time, end_time = _get_time_window(query.lookback_minutes)

    expected_points = query.lookback_minutes // 5

    try:
        with aws_error_boundary():
            client = _get_verified_client(manager, settings, region)

            response = client.get_metric_data(
                StartTime=start_time,
                EndTime=end_time,
                MetricDataQueries=[
                    {
                        "Id": "cpu",
                        "MetricStat": {
                            "Metric": {
                                "Namespace": "AWS/EC2",
                                "MetricName": "CPUUtilization",
                                "Dimensions": [
                                    {
                                        "Name": "InstanceId",
                                        "Value": query.instance_id,
                                    }
                                ],
                            },
                            "Period": CPU_PERIOD,
                            "Stat": "Average",
                        },
                        "ReturnData": True,
                    }
                ],
                ScanBy="TimestampAscending",
                MaxDatapoints=expected_points,
            )

            points, data_status = _parse_cpu_points(response)

    except AWSIntegrationError as exc:
        return CPUUtilizationResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    values = [point.average for point in points]

    return CPUUtilizationResult(
        status="ok",
        region=region,
        cpu=CPUUtilizationInfo(
            instance_id=query.instance_id,
            start_time=start_time,
            end_time=end_time,
            expected_points=expected_points,
            data_status=data_status,
            points=points,
            minimum_period_average=(min(values) if values else None),
            maximum_period_average=(max(values) if values else None),
            mean_period_average=(round(mean(values), 2) if values else None),
        ),
    )


def _parse_alarm(
    data: dict[str, Any],
    alarm_type: AlarmType,
) -> AlarmInfo:
    """Convert an AWS alarm into selected structured fields."""

    instance_id = next(
        (
            dimension.get("Value")
            for dimension in data.get("Dimensions", [])
            if dimension.get("Name") == "InstanceId"
        ),
        None,
    )

    return AlarmInfo(
        alarm_name=data["AlarmName"],
        alarm_type=alarm_type,
        state=data["StateValue"],
        state_updated_at=data.get("StateUpdatedTimestamp"),
        actions_enabled=data.get("ActionsEnabled"),
        namespace=data.get("Namespace"),
        metric_name=data.get("MetricName"),
        instance_id=instance_id,
        statistic=(data.get("Statistic") or data.get("ExtendedStatistic")),
        threshold=data.get("Threshold"),
        comparison_operator=data.get("ComparisonOperator"),
        period_seconds=data.get("Period"),
        evaluation_periods=data.get("EvaluationPeriods"),
        datapoints_to_alarm=data.get("DatapointsToAlarm"),
        treat_missing_data=data.get("TreatMissingData"),
        metric_query_count=len(data.get("Metrics", [])),
    )


def _parse_alarms(
    response: dict[str, Any],
) -> list[AlarmInfo]:
    """Parse both metric and composite alarms."""

    metric_alarms = [
        _parse_alarm(alarm, "MetricAlarm") for alarm in response.get("MetricAlarms", [])
    ]

    composite_alarms = [
        _parse_alarm(alarm, "CompositeAlarm") for alarm in response.get("CompositeAlarms", [])
    ]

    return metric_alarms + composite_alarms


def list_alarms(
    manager: AWSClientManager,
    settings: Settings,
    query: AlarmListQuery,
) -> AlarmListResult:
    """Retrieve one page of CloudWatch alarms."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = _get_verified_client(manager, settings, region)

            params: dict[str, Any] = {
                "AlarmTypes": ALARM_TYPES,
                "MaxRecords": query.page_size,
            }

            if query.state is not None:
                params["StateValue"] = query.state

            if query.next_token is not None:
                params["NextToken"] = query.next_token

            response = client.describe_alarms(**params)

            alarms = _parse_alarms(response)

    except AWSIntegrationError as exc:
        return AlarmListResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return AlarmListResult(
        status="ok",
        region=region,
        alarms=alarms,
        next_token=response.get("NextToken"),
    )


def get_alarm(
    manager: AWSClientManager,
    settings: Settings,
    query: AlarmDetailQuery,
) -> AlarmDetailResult:
    """Retrieve one CloudWatch alarm by exact name."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = _get_verified_client(manager, settings, region)

            response = client.describe_alarms(
                AlarmNames=[query.alarm_name],
                AlarmTypes=ALARM_TYPES,
            )

            for alarm in _parse_alarms(response):
                if alarm.alarm_name == query.alarm_name:
                    return AlarmDetailResult(
                        status="ok",
                        region=region,
                        alarm=alarm,
                    )

            if response.get("NextToken"):
                raise AWSIntegrationError(AWSFailureCode.SDK_ERROR)

            raise AWSIntegrationError(AWSFailureCode.RESOURCE_NOT_FOUND)

    except AWSIntegrationError as exc:
        return AlarmDetailResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )
