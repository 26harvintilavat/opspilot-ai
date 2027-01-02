from typing import Any

from opspilot_ai.core.config import Settings
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.errors import (
    AWSFailureCode,
    AWSIntegrationError,
    aws_error_boundary,
)
from opspilot_ai.schemas.aws.ebs import (
    EBSDetailResult,
    EBSListQuery,
    EBSListResult,
    EBSVolume,
    EBSVolumeAttachment,
    EBSVolumeQuery,
)
from opspilot_ai.services.aws.ec2 import (
    get_verified_ec2_client,
)


def _parse_volume(
    data: dict[str, Any],
) -> EBSVolume:
    """Convert an AWS EBS response into a structured model."""

    name = next(
        (tag.get("Value") for tag in data.get("Tags", []) if tag.get("Key") == "Name"),
        None,
    )

    attachments = [
        EBSVolumeAttachment(
            instance_id=item.get("InstanceId"),
            device=item.get("Device"),
            state=item.get("State"),
            attached_at=item.get("AttachTime"),
            delete_on_termination=item.get("DeleteOnTermination"),
        )
        for item in data.get("Attachments", [])
    ]

    return EBSVolume(
        volume_id=data["VolumeId"],
        name=name,
        size_gib=data["Size"],
        volume_type=data["VolumeType"],
        state=data["State"],
        encrypted=data.get("Encrypted"),
        availability_zone=data.get("AvailabilityZone"),
        iops=data.get("Iops"),
        throughput_mibps=data.get("Throughput"),
        created_at=data.get("CreateTime"),
        multi_attach_enabled=data.get("MultiAttachEnabled"),
        attachments=attachments,
    )


def _build_list_params(
    query: EBSListQuery,
) -> dict[str, Any]:
    """Build validated EBS discovery parameters."""

    params: dict[str, Any] = {
        "MaxResults": query.page_size,
    }

    filters: list[dict[str, Any]] = []

    if query.state is not None:
        filters.append(
            {
                "Name": "status",
                "Values": [query.state],
            }
        )

    if query.encrypted is not None:
        filters.append(
            {
                "Name": "encrypted",
                "Values": [str(query.encrypted).lower()],
            }
        )

    if query.instance_id is not None:
        filters.append(
            {
                "Name": "attachment.instance-id",
                "Values": [query.instance_id],
            }
        )

    if filters:
        params["Filters"] = filters

    if query.next_token is not None:
        params["NextToken"] = query.next_token

    return params


def list_volumes(
    manager: AWSClientManager,
    settings: Settings,
    query: EBSListQuery,
) -> EBSListResult:
    """Retrieve one page of EBS volumes."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(
                manager,
                settings,
                region,
            )

            response = client.describe_volumes(**_build_list_params(query))

    except AWSIntegrationError as exc:
        return EBSListResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    return EBSListResult(
        status="ok",
        region=region,
        volumes=[_parse_volume(volume) for volume in response.get("Volumes", [])],
        next_token=response.get("NextToken"),
    )


def get_volume(
    manager: AWSClientManager,
    settings: Settings,
    query: EBSVolumeQuery,
) -> EBSDetailResult:
    """Retrieve details of one EBS volume."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(
                manager,
                settings,
                region,
            )

            response = client.describe_volumes(
                VolumeIds=[query.volume_id],
            )

            for volume in response.get("Volumes", []):
                if volume["VolumeId"] == query.volume_id:
                    return EBSDetailResult(
                        status="ok",
                        region=region,
                        volume=_parse_volume(volume),
                    )

            raise AWSIntegrationError(AWSFailureCode.RESOURCE_NOT_FOUND)

    except AWSIntegrationError as exc:
        return EBSDetailResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )
