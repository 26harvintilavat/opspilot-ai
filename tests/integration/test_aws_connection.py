from unittest.mock import Mock

import pytest
from fastmcp import Client

from opspilot_ai.core.config import Settings
from opspilot_ai.server import create_server


async def test_aws_connection_tool(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    arn = "arn:aws:iam::123456789012:user/opspilot-dev"

    settings = Settings(
        _env_file=None,
        aws_expected_principal_arn=arn,
    )

    manager = Mock()

    manager.get_client.return_value.get_caller_identity.return_value = {
        "Account": "123456789012",
        "Arn": arn,
    }

    monkeypatch.setattr(
        "opspilot_ai.server.AWSClientManager",
        Mock(return_value=manager),
    )

    server = create_server(settings)

    async with Client(server) as client:
        result = await client.call_tool(
            "check_aws_connection",
            {},
        )

        assert not result.is_error

        assert result.structured_content == {
            "status": "connected",
            "region": "eu-central-1",
            "identity_verified": True,
            "account_id_masked": "********9012",
            "error_code": None,
            "message": "AWS identity verified successfully.",
        }

    manager.close.assert_called_once()
