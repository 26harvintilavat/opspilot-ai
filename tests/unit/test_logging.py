
import logging

import pytest

from opspilot_ai.core.logging import configure_logging


@pytest.fixture
def app_logger(monkeypatch: pytest.MonkeyPatch):
    logger = logging.getLogger("opspilot_ai")

    monkeypatch.setattr(logger, "handlers", [])
    monkeypatch.setattr(logger, "level", logger.level)
    monkeypatch.setattr(logger, "propagate", logger.propagate)

    yield logger

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()


def test_logs_are_written_to_stderr(
    app_logger: logging.Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO")

    app_logger.info("OpsPilot test message")

    captured = capsys.readouterr()

    assert captured.out == ""
    assert "OpsPilot test message" in captured.err


def test_logging_level_filters_debug(
    app_logger: logging.Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO")

    app_logger.debug("Hidden debug message")
    app_logger.info("Visible info message")

    captured = capsys.readouterr()

    assert "Hidden debug message" not in captured.err
    assert "Visible info message" in captured.err


def test_logging_configuration_is_idempotent(
    app_logger: logging.Logger,
) -> None:
    configure_logging("INFO")
    configure_logging("INFO")

    assert len(app_logger.handlers) == 1
