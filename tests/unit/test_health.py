from opspilot_ai.schemas.health import ServerHealth
from opspilot_ai.tools.health import check_server_health


def test_check_server_health() -> None:
    result = check_server_health()

    assert isinstance(result, ServerHealth)
    assert result.server == "OpsPilot AI"
    assert result.status == "ok"
    assert result.aws_checked is False
