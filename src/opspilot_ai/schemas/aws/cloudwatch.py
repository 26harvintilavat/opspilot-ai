from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ec2 import (
    InstanceId,
    PageSize,
    PageToken,
)

LookbackMinutes = Annotated[
    int,
    Field(ge=5, le=1440, multiple_of=5),
]

AlarmName = Annotated[
    str,
    StringConstraints(min_length=1, max_length=255),
]

AlarmState = Literal[
    "OK",
    "ALARM",
    "INSUFFICIENT_DATA",
]

AlarmType = Literal[
    "MetricAlarm",
    "CompositeAlarm",
]

MetricDataStatus = Literal[
    "complete",
    "partial",
    "no_data",
]


class CPUUtilizationQuery(BaseModel):
    instance_id: InstanceId
    region: AWSRegion | None = None
    lookback_minutes: LookbackMinutes = 60


class AlarmListQuery(BaseModel):
    region: AWSRegion | None = None
    state: AlarmState | None = None
    page_size: PageSize = 50
    next_token: PageToken | None = None


class AlarmDetailQuery(BaseModel):
    alarm_name: AlarmName
    region: AWSRegion | None = None


class CPUDataPoint(BaseModel):
    timestamp: datetime
    average: float


class CPUUtilizationInfo(BaseModel):
    instance_id: str
    start_time: datetime
    end_time: datetime
    period_seconds: int = 300
    unit: Literal["Percent"] = "Percent"
    data_status: MetricDataStatus
    expected_points: int
    points: list[CPUDataPoint] = Field(default_factory=list)
    minimum_period_average: float | None = None
    maximum_period_average: float | None = None
    mean_period_average: float | None = None


class AlarmInfo(BaseModel):
    alarm_name: str
    alarm_type: AlarmType
    state: AlarmState
    state_updated_at: datetime | None = None
    actions_enabled: bool | None = None

    namespace: str | None = None
    metric_name: str | None = None
    instance_id: str | None = None

    statistic: str | None = None
    threshold: float | None = None
    comparison_operator: str | None = None
    period_seconds: int | None = None
    evaluation_periods: int | None = None
    datapoints_to_alarm: int | None = None
    treat_missing_data: str | None = None
    metric_query_count: int = 0


class CloudWatchResult(BaseModel):
    status: Literal["ok", "error"]
    region: str
    error_code: str | None = None
    message: str | None = None


class CPUUtilizationResult(CloudWatchResult):
    cpu: CPUUtilizationInfo | None = None


class AlarmListResult(CloudWatchResult):
    alarms: list[AlarmInfo] = Field(default_factory=list)
    next_token: str | None = None


class AlarmDetailResult(CloudWatchResult):
    alarm: AlarmInfo | None = None
