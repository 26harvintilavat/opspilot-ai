from typing import Any

from botocore.client import BaseClient

from opspilot_ai.core.config import Settings
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.integrations.aws.errors import (
    AWSFailureCode,
    AWSIntegrationError,
    aws_error_boundary,
)
from opspilot_ai.schemas.aws.ec2 import (
    EC2DetailResult,
    EC2Instance,
    EC2InstanceHealth,
    EC2InstanceQuery,
    EC2ListQuery,
    EC2ListResult,
    EC2StatusResult,
)
from opspilot_ai.services.aws.sts import require_verified_identity


def get_verified_ec2_client(
    manager: AWSClientManager,
    settings: Settings,
    region: str,
) -> BaseClient:
    """Return an EC2 client after region and identity verification."""

    if region not in settings.aws_allowed_regions:
        raise AWSIntegrationError(AWSFailureCode.CONFIGURATION_ERROR)

    require_verified_identity(manager, settings)

    return manager.get_client("ec2", region=region)


def _parse_instance(data: dict[str, Any]) -> EC2Instance:
    """Convert an AWS instance response into a structured model."""

    name = next(
        (tag.get("Value") for tag in data.get("Tags", []) if tag.get("Key") == "Name"),
        None,
    )

    volume_ids = [
        mapping["Ebs"]["VolumeId"]
        for mapping in data.get("BlockDeviceMappings", [])
        if mapping.get("Ebs", {}).get("VolumeId")
    ]

    return EC2Instance(
        instance_id=data["InstanceId"],
        name=name,
        instance_type=data["InstanceType"],
        state=data["State"]["Name"],
        availability_zone=data.get("Placement", {}).get("AvailabilityZone"),
        private_ip=data.get("PrivateIpAddress"),
        public_ip=data.get("PublicIpAddress"),
        launched_at=data.get("LaunchTime"),
        volume_ids=volume_ids,
        vpc_id=data.get("VpcId"),
        subnet_id=data.get("SubnetId"),
        security_group_ids=[group["GroupId"] for group in data.get("SecurityGroups", [])],
    )


def list_instances(
    manager: AWSClientManager,
    settings: Settings,
    query: EC2ListQuery,
) -> EC2ListResult:
    """Retrieve one page of EC2 instances."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(manager, settings, region)

            params: dict[str, Any] = {
                "MaxResults": query.page_size,
            }

            if query.state is not None:
                params["Filters"] = [
                    {
                        "Name": "instance-state-name",
                        "Values": [query.state],
                    }
                ]

            if query.next_token is not None:
                params["NextToken"] = query.next_token

            response = client.describe_instances(**params)

    except AWSIntegrationError as exc:
        return EC2ListResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    instances = [
        _parse_instance(instance)
        for reservation in response.get("Reservations", [])
        for instance in reservation.get("Instances", [])
    ]

    return EC2ListResult(
        status="ok",
        region=region,
        instances=instances,
        next_token=response.get("NextToken"),
    )


def get_instance(
    manager: AWSClientManager,
    settings: Settings,
    query: EC2InstanceQuery,
) -> EC2DetailResult:
    """Retrieve details of a single EC2 instance."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(manager, settings, region)

            response = client.describe_instances(
                InstanceIds=[query.instance_id],
            )

            for reservation in response.get("Reservations", []):
                for instance in reservation.get("Instances", []):
                    if instance["InstanceId"] == query.instance_id:
                        return EC2DetailResult(
                            status="ok",
                            region=region,
                            instance=_parse_instance(instance),
                        )

            raise AWSIntegrationError(AWSFailureCode.RESOURCE_NOT_FOUND)

    except AWSIntegrationError as exc:
        return EC2DetailResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )


def get_instance_status(
    manager: AWSClientManager,
    settings: Settings,
    query: EC2InstanceQuery,
) -> EC2StatusResult:
    """Retrieve AWS health checks for an EC2 instance."""

    region = query.region or settings.aws_region

    try:
        with aws_error_boundary():
            client = get_verified_ec2_client(manager, settings, region)

            response = client.describe_instance_status(
                InstanceIds=[query.instance_id],
                IncludeAllInstances=True,
            )

    except AWSIntegrationError as exc:
        return EC2StatusResult(
            status="error",
            region=region,
            error_code=exc.code.value,
            message=str(exc),
        )

    for item in response.get("InstanceStatuses", []):
        if item.get("InstanceId") != query.instance_id:
            continue

        return EC2StatusResult(
            status="ok",
            region=region,
            health=EC2InstanceHealth(
                instance_id=query.instance_id,
                available=True,
                state=item.get("InstanceState", {}).get("Name"),
                system_status=item.get("SystemStatus", {}).get("Status"),
                instance_status=item.get("InstanceStatus", {}).get("Status"),
                attached_ebs_status=item.get("AttachedEbsStatus", {}).get("Status"),
            ),
        )

    return EC2StatusResult(
        status="ok",
        region=region,
        health=EC2InstanceHealth(
            instance_id=query.instance_id,
            available=False,
        ),
        message="AWS returned no instance status information.",
    )
