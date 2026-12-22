import logging

from fastmcp import FastMCP

from opspilot_ai.core.config import load_settings
from opspilot_ai.core.exceptions import ConfigurationError
from opspilot_ai.core.logging import configure_logging

logger = logging.getLogger("opspilot_ai.server")

mcp = FastMCP(
    name="OpsPilot AI",
    instructions=(
        "A read-only cloud operations assistant designed to retrieve "
        "AWS infrastructure information and support incident investigation."
    ),
)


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

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
