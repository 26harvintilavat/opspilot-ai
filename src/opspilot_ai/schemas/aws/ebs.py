from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ec2 import (
    EC2Result,
    InstanceId,
    PageSize,
    PageToken,
)

VolumeId = Annotated[
    str,
    StringConstraints(
        pattern=r"^vol-(?:[0-9a-f]{8}|[0-9a-f]{17})$",
    ),
]

VolumeState = Literal[
    "creating",
    "available",
    "in-use",
    "deleting",
    "deleted",
    "error",
]


class EBSListQuery(BaseModel):
    region: AWSRegion | None = None
    state: VolumeState | None = None
    encrypted: bool | None = None
    instance_id: InstanceId | None = None
    page_size: PageSize = 50
    next_token: PageToken | None = None


class EBSVolumeQuery(BaseModel):
    volume_id: VolumeId
    region: AWSRegion | None = None


class EBSVolumeAttachment(BaseModel):
    instance_id: str | None = None
    device: str | None = None
    state: str | None = None
    attached_at: datetime | None = None
    delete_on_termination: bool | None = None


class EBSVolume(BaseModel):
    volume_id: str
    name: str | None = None
    size_gib: int
    volume_type: str
    state: str
    encrypted: bool | None = None
    availability_zone: str | None = None
    iops: int | None = None
    throughput_mibps: int | None = None
    created_at: datetime | None = None
    multi_attach_enabled: bool | None = None

    attachments: list[EBSVolumeAttachment] = Field(default_factory=list)


class EBSListResult(EC2Result):
    volumes: list[EBSVolume] = Field(default_factory=list)
    next_token: str | None = None


class EBSDetailResult(EC2Result):
    volume: EBSVolume | None = None
