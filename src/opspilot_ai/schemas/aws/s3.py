from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from opspilot_ai.core.config import AWSRegion
from opspilot_ai.schemas.aws.ec2 import PageSize

BucketName = Annotated[
    str,
    StringConstraints(
        pattern=r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$",
    ),
]

S3PageToken = Annotated[
    str,
    StringConstraints(min_length=1, max_length=1024),
]


class S3ListQuery(BaseModel):
    region: AWSRegion | None = None
    page_size: PageSize = 50
    next_token: S3PageToken | None = None


class S3BucketQuery(BaseModel):
    bucket_name: BucketName
    region: AWSRegion | None = None


class S3BucketInfo(BaseModel):
    bucket_name: str
    region: str
    created_at: datetime | None = None


class S3BucketDetails(BaseModel):
    bucket_name: str
    region: str
    versioning_status: str
    encryption_algorithms: list[str] | None = None


class S3PublicAccessBlock(BaseModel):
    block_public_acls: bool
    ignore_public_acls: bool
    block_public_policy: bool
    restrict_public_buckets: bool


class S3PublicAccessInfo(BaseModel):
    bucket_name: str
    region: str
    public_access_block: S3PublicAccessBlock | None = None
    bucket_policy_present: bool
    policy_is_public: bool | None = None


class S3Result(BaseModel):
    status: Literal["ok", "error"]
    region: str
    error_code: str | None = None
    message: str | None = None


class S3ListResult(S3Result):
    buckets: list[S3BucketInfo] = Field(default_factory=list)
    next_token: str | None = None


class S3DetailResult(S3Result):
    bucket: S3BucketDetails | None = None


class S3PublicAccessResult(S3Result):
    public_access: S3PublicAccessInfo | None = None
