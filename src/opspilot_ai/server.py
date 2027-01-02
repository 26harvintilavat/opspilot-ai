import logging
from collections.abc import AsyncIterator

from fastmcp import FastMCP
from fastmcp.server.lifespan import lifespan

from opspilot_ai.core.config import Settings, load_settings
from opspilot_ai.core.exceptions import ConfigurationError
from opspilot_ai.core.logging import configure_logging
from opspilot_ai.integrations.aws.client import AWSClientManager
from opspilot_ai.tools.aws.cloudwatch import (
    get_cloudwatch_alarm,
    get_ec2_cpu_utilization,
    list_cloudwatch_alarms,
)
from opspilot_ai.tools.aws.connection import check_aws_connection
from opspilot_ai.tools.aws.ebs import (
    get_ebs_volume,
    list_ebs_volumes,
    list_instance_volumes,
)
from opspilot_ai.tools.aws.ec2 import (
    get_ec2_instance,
    get_ec2_instance_status,
    list_ec2_instances,
)
from opspilot_ai.tools.aws.network import (
    get_security_group,
    list_security_groups,
    list_subnets,
    list_vpcs,
)
from opspilot_ai.tools.aws.s3 import (
    get_s3_bucket_details,
    get_s3_bucket_public_access,
    list_s3_buckets,
)
from opspilot_ai.tools.health import check_server_health

logger = logging.getLogger("opspilot_ai.server")


def create_server(settings: Settings | None = None) -> FastMCP:
    """Create an OpsPilot MCP server."""

    @lifespan
    async def server_lifespan(
        server: FastMCP,
    ) -> AsyncIterator[dict[str, object]]:
        active_settings = load_settings() if settings is None else settings

        manager = AWSClientManager(active_settings)

        try:
            yield {
                "settings": active_settings,
                "aws_manager": manager,
            }

        finally:
            manager.close()

    return FastMCP(
        name="OpsPilot AI",
        instructions=(
            "A read-only cloud operations assistant designed to retrieve "
            "AWS infrastructure information and support incident investigation."
        ),
        lifespan=server_lifespan,
        tools=[
            check_server_health,
            check_aws_connection,
            list_ec2_instances,
            get_ec2_instance,
            get_ec2_instance_status,
            list_vpcs,
            list_subnets,
            list_security_groups,
            get_security_group,
            list_ebs_volumes,
            get_ebs_volume,
            list_instance_volumes,
            list_s3_buckets,
            get_s3_bucket_details,
            get_s3_bucket_public_access,
            get_ec2_cpu_utilization,
            list_cloudwatch_alarms,
            get_cloudwatch_alarm,
        ],
    )


mcp = create_server()


def main() -> None:
    try:
        settings = load_settings()

    except ConfigurationError as exc:
        configure_logging("ERROR")
        logger.error("%s", exc)
        raise SystemExit(2) from None

    configure_logging(settings.log_level)

    logger.info(
        "Starting OpsPilot AI in %s environment",
        settings.environment,
    )

    server = create_server(settings)
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
