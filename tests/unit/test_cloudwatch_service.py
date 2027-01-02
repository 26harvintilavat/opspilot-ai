from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from pydantic import ValidationError

from opspilot_ai.core.config import Settings
from opspilot_ai.schemas.aws.cloudwatch import (
    AlarmDetailQuery,
    AlarmListQuery,
    CPUUtilizationQuery,
)
from opspilot_ai.services.aws.cloudwatch import (
    get_alarm,
    get_cpu_utilization,
    list_alarms,
)

REGION = "eu-central-1"
ACCOUNT = "123456789012"
ARN = f"arn:aws:iam::{ACCOUNT}:user/opspilot-dev"
INSTANCE_ID = "i-0123456789abcdef0"
ALARM_NAME = "opspilot-high-cpu"

TIMESTAMPS = [
    datetime(2027, 1, 1, 10, 0, tzinfo=UTC),
    datetime(2027, 1, 1, 10, 5, tzinfo=UTC),
    datetime(2027, 1, 1, 10, 10, tzinfo=UTC),
]


@pytest.fixture
def aws_context():
    settings = Settings(
        aws_region=REGION,
        aws_allowed_regions=(REGION,),
        aws_expected_principal_arn=ARN,
    )

    manager = MagicMock()
    sts = MagicMock()
    cloudwatch = MagicMock()

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": ARN,
    }

    clients = {
        "sts": sts,
        "cloudwatch": cloudwatch,
    }

    manager.get_client.side_effect = lambda service, region=None: clients[service]

    return manager, settings, sts, cloudwatch


def test_cpu_utilization(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.get_metric_data.return_value = {
        "MetricDataResults": [
            {
                "Id": "cpu",
                "StatusCode": "Complete",
                "Timestamps": TIMESTAMPS,
                "Values": [20.0, 40.0, 60.0],
            }
        ]
    }

    result = get_cpu_utilization(
        manager,
        settings,
        CPUUtilizationQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "ok"
    assert result.cpu is not None
    assert result.cpu.data_status == "complete"
    assert len(result.cpu.points) == 3
    assert result.cpu.expected_points == 12
    assert result.cpu.minimum_period_average == 20.0
    assert result.cpu.maximum_period_average == 60.0
    assert result.cpu.mean_period_average == 40.0

    args = cloudwatch.get_metric_data.call_args.kwargs

    assert args["MaxDatapoints"] == 12
    assert args["EndTime"].minute % 5 == 0
    assert args["EndTime"] - args["StartTime"] == (result.cpu.end_time - result.cpu.start_time)

    metric_stat = args["MetricDataQueries"][0]["MetricStat"]

    assert metric_stat["Period"] == 300
    assert metric_stat["Stat"] == "Average"
    assert metric_stat["Metric"]["Namespace"] == "AWS/EC2"
    assert metric_stat["Metric"]["MetricName"] == "CPUUtilization"
    assert metric_stat["Metric"]["Dimensions"] == [
        {
            "Name": "InstanceId",
            "Value": INSTANCE_ID,
        }
    ]


def test_cpu_no_data(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.get_metric_data.return_value = {
        "MetricDataResults": [
            {
                "Id": "cpu",
                "StatusCode": "Complete",
                "Timestamps": [],
                "Values": [],
            }
        ]
    }

    result = get_cpu_utilization(
        manager,
        settings,
        CPUUtilizationQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "ok"
    assert result.cpu is not None
    assert result.cpu.data_status == "no_data"
    assert result.cpu.points == []
    assert result.cpu.mean_period_average is None


def test_cpu_partial_data(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.get_metric_data.return_value = {
        "MetricDataResults": [
            {
                "Id": "cpu",
                "StatusCode": "PartialData",
                "Timestamps": TIMESTAMPS[:1],
                "Values": [40.0],
            }
        ],
        "NextToken": "next-metric-page",
    }

    result = get_cpu_utilization(
        manager,
        settings,
        CPUUtilizationQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "ok"
    assert result.cpu is not None
    assert result.cpu.data_status == "partial"
    assert len(result.cpu.points) == 1


def test_cpu_points_sorted(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.get_metric_data.return_value = {
        "MetricDataResults": [
            {
                "Id": "cpu",
                "StatusCode": "Complete",
                "Timestamps": list(reversed(TIMESTAMPS)),
                "Values": [60.0, 40.0, 20.0],
            }
        ]
    }

    result = get_cpu_utilization(
        manager,
        settings,
        CPUUtilizationQuery(instance_id=INSTANCE_ID),
    )

    assert result.cpu is not None
    assert result.cpu.points[0].timestamp == TIMESTAMPS[0]
    assert result.cpu.points[0].average == 20.0
    assert result.cpu.points[-1].average == 60.0


def test_cpu_forbidden_result(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.get_metric_data.return_value = {
        "MetricDataResults": [
            {
                "Id": "cpu",
                "StatusCode": "Forbidden",
            }
        ]
    }

    result = get_cpu_utilization(
        manager,
        settings,
        CPUUtilizationQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_ACCESS_DENIED"


def test_list_alarms(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.describe_alarms.return_value = {
        "MetricAlarms": [
            {
                "AlarmName": ALARM_NAME,
                "StateValue": "ALARM",
                "Threshold": 80.0,
                "Namespace": "AWS/EC2",
                "MetricName": "CPUUtilization",
            }
        ],
        "CompositeAlarms": [
            {
                "AlarmName": "application-health",
                "StateValue": "ALARM",
            }
        ],
        "NextToken": "next-page",
    }

    result = list_alarms(
        manager,
        settings,
        AlarmListQuery(state="ALARM"),
    )

    assert result.status == "ok"
    assert len(result.alarms) == 2
    assert result.alarms[0].alarm_type == "MetricAlarm"
    assert result.alarms[1].alarm_type == "CompositeAlarm"
    assert result.next_token == "next-page"

    cloudwatch.describe_alarms.assert_called_once_with(
        AlarmTypes=["MetricAlarm", "CompositeAlarm"],
        MaxRecords=50,
        StateValue="ALARM",
    )


def test_list_alarms_pagination(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.describe_alarms.return_value = {
        "MetricAlarms": [],
        "CompositeAlarms": [],
    }

    result = list_alarms(
        manager,
        settings,
        AlarmListQuery(next_token="next-page"),
    )

    assert result.status == "ok"
    assert result.alarms == []

    cloudwatch.describe_alarms.assert_called_once_with(
        AlarmTypes=["MetricAlarm", "CompositeAlarm"],
        MaxRecords=50,
        NextToken="next-page",
    )


def test_get_alarm(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.describe_alarms.return_value = {
        "MetricAlarms": [
            {
                "AlarmName": ALARM_NAME,
                "StateValue": "OK",
                "Threshold": 80.0,
                "ComparisonOperator": "GreaterThanThreshold",
                "Period": 300,
                "EvaluationPeriods": 2,
                "Dimensions": [
                    {
                        "Name": "InstanceId",
                        "Value": INSTANCE_ID,
                    }
                ],
            }
        ]
    }

    result = get_alarm(
        manager,
        settings,
        AlarmDetailQuery(alarm_name=ALARM_NAME),
    )

    assert result.status == "ok"
    assert result.alarm is not None
    assert result.alarm.threshold == 80.0
    assert result.alarm.period_seconds == 300
    assert result.alarm.instance_id == INSTANCE_ID

    cloudwatch.describe_alarms.assert_called_once_with(
        AlarmNames=[ALARM_NAME],
        AlarmTypes=["MetricAlarm", "CompositeAlarm"],
    )


def test_alarm_not_found(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.describe_alarms.return_value = {
        "MetricAlarms": [],
        "CompositeAlarms": [],
    }

    result = get_alarm(
        manager,
        settings,
        AlarmDetailQuery(alarm_name="missing-alarm"),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_RESOURCE_NOT_FOUND"


def test_access_denied(aws_context):
    manager, settings, _, cloudwatch = aws_context

    cloudwatch.describe_alarms.side_effect = ClientError(
        {
            "Error": {
                "Code": "AccessDenied",
                "Message": "Sensitive AWS details",
            }
        },
        "DescribeAlarms",
    )

    result = list_alarms(
        manager,
        settings,
        AlarmListQuery(),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_ACCESS_DENIED"
    assert result.message is not None
    assert "Sensitive AWS details" not in result.message


def test_disallowed_region(aws_context):
    manager, settings, _, _ = aws_context

    result = list_alarms(
        manager,
        settings,
        AlarmListQuery(region="eu-north-1"),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_CONFIGURATION_ERROR"

    manager.get_client.assert_not_called()


def test_identity_mismatch(aws_context):
    manager, settings, sts, cloudwatch = aws_context

    sts.get_caller_identity.return_value = {
        "Account": ACCOUNT,
        "Arn": f"arn:aws:iam::{ACCOUNT}:root",
    }

    result = get_cpu_utilization(
        manager,
        settings,
        CPUUtilizationQuery(instance_id=INSTANCE_ID),
    )

    assert result.status == "error"
    assert result.error_code == "AWS_IDENTITY_MISMATCH"

    cloudwatch.get_metric_data.assert_not_called()


@pytest.mark.parametrize(
    "lookback_minutes",
    [0, 4, 17, 1445],
)
def test_invalid_lookback(lookback_minutes):
    with pytest.raises(ValidationError):
        CPUUtilizationQuery(
            instance_id=INSTANCE_ID,
            lookback_minutes=lookback_minutes,
        )
