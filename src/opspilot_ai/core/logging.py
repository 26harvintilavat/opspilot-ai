import logging
import sys

from opspilot_ai.core.config import LogLevel


def configure_logging(log_level: LogLevel = "INFO") -> None:
    logger = logging.getLogger("opspilot_ai")
    logger.setLevel(log_level)
    logger.propagate = False

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    handler = logging.StreamHandler(sys.stderr)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    handler.setFormatter(formatter)
    logger.addHandler(handler)