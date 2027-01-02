from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from opspilot_ai.core.config import AWSRegion

InstanceId = Annotated[
    str,
    StringConstraints(
        pattern=r"^i-(?:[0-9a-f]{8}|[0-9a-f]{17})$",
    ),
]

EC2State = Literal[
    "pending",
    "running",
    "shutting-down",
    "terminated",
    "stopping",
    "stopped",
]

PageSize = Annotated[int, Field(ge=5, le=100)]

PageToken = Annotated[
    str,
    StringConstraints(min_length=1, max_length=8192),
]


class EC2ListQuery(BaseModel):
    region: AWSRegion | None = None
    state: EC2State | None = None
    page_size: PageSize = 50
    next_token: PageToken | None = None


class EC2InstanceQuery(BaseModel):
    instance_id: InstanceId
    region: AWSRegion | None = None


class EC2Instance(BaseModel):
    instance_id: str
    name: str | None = None
    instance_type: str
    state: str
    availability_zone: str | None = None
    private_ip: str | None = None
    public_ip: str | None = None
    launched_at: datetime | None = None
    volume_ids: list[str] = Field(default_factory=list)
    vpc_id: str | None = None
    subnet_id: str | None = None
    security_group_ids: list[str] = Field(default_factory=list)


class EC2InstanceHealth(BaseModel):
    instance_id: str
    available: bool
    state: str | None = None
    system_status: str | None = None
    instance_status: str | None = None
    attached_ebs_status: str | None = None


class EC2Result(BaseModel):
    status: Literal["ok", "error"]
    region: str
    error_code: str | None = None
    message: str | None = None


class EC2ListResult(EC2Result):
    instances: list[EC2Instance] = Field(default_factory=list)
    next_token: str | None = None


class EC2DetailResult(EC2Result):
    instance: EC2Instance | None = None


class EC2StatusResult(EC2Result):
    health: EC2InstanceHealth | None = None
