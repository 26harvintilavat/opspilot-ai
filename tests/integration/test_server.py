from pathlib import Path

from fastmcp import Client

from opspilot_ai.server import mcp


async def test_server_in_memory() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()

        names = [tool.name for tool in tools]

        assert "check_server_health" in names
        assert "check_aws_connection" in names
        assert "list_ec2_instances" in names
        assert "get_ec2_instance" in names
        assert "get_ec2_instance_status" in names
        assert "list_vpcs" in names
        assert "list_subnets" in names
        assert "list_security_groups" in names
        assert "get_security_group" in names
        assert "list_ebs_volumes" in names
        assert "get_ebs_volume" in names
        assert "list_instance_volumes" in names

        result = await client.call_tool(
            "check_server_health",
            {},
        )

        assert not result.is_error
        assert result.structured_content == {
            "server": "OpsPilot AI",
            "status": "ok",
            "aws_checked": False,
        }


async def test_server_stdio() -> None:
    project_root = Path(__file__).resolve().parents[2]
    server_path = project_root / "src" / "opspilot_ai" / "server.py"

    async with Client(server_path) as client:
        tools = await client.list_tools()

        names = [tool.name for tool in tools]

        assert "check_server_health" in names
        assert "check_aws_connection" in names
        assert "list_ec2_instances" in names
        assert "get_ec2_instance" in names
        assert "get_ec2_instance_status" in names
        assert "list_vpcs" in names
        assert "list_subnets" in names
        assert "list_security_groups" in names
        assert "get_security_group" in names
        assert "list_ebs_volumes" in names
        assert "get_ebs_volume" in names
        assert "list_instance_volumes" in names

        result = await client.call_tool(
            "check_server_health",
            {},
        )

        assert not result.is_error
        assert result.structured_content == {
            "server": "OpsPilot AI",
            "status": "ok",
            "aws_checked": False,
        }
