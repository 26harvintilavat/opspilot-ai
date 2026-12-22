import logging

from opspilot_ai.schemas.health import ServerHealth

logger = logging.getLogger(__name__)


def check_server_health() -> ServerHealth:
    """Check whether OpsPilot responds to MCP requests.

    This tool does not check AWS connectivity or infrastructure health.
    """
    logger.debug("Executing server health check")

    return ServerHealth(
        server="OpsPilot AI",
        status="ok",
        aws_checked=False,
    )
