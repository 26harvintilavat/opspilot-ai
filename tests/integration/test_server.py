from pathlib import Path

from fastmcp import Client

from opspilot_ai.server import mcp

EXPECTED_TOOLS = frozenset(
    {
        # Health and connectivity
        "check_server_health",
        "check_aws_connection",
        # EC2
        "list_ec2_instances",
        "get_ec2_instance",
        "get_ec2_instance_status",
        # Networking
        "list_vpcs",
        "list_subnets",
        "list_security_groups",
        "get_security_group",
        # EBS
        "list_ebs_volumes",
        "get_ebs_volume",
        "list_instance_volumes",
        # S3
        "list_s3_buckets",
        "get_s3_bucket_details",
        "get_s3_bucket_public_access",
        # CloudWatch
        "get_ec2_cpu_utilization",
        "list_cloudwatch_alarms",
        "get_cloudwatch_alarm",
    }
)


async def assert_server_contract(client: Client) -> None:
    """Verify the MCP tool inventory and health response."""

    tools = await client.list_tools()

    names = [tool.name for tool in tools]

    assert set(names) == EXPECTED_TOOLS
    assert len(names) == len(EXPECTED_TOOLS)

    for tool in tools:
        properties = tool.input_schema.get("properties", {})

        assert "ctx" not in properties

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


async def test_server_in_memory() -> None:
    async with Client(mcp) as client:
        await assert_server_contract(client)


async def test_server_stdio() -> None:
    project_root = Path(__file__).resolve().parents[2]

    server_path = project_root / "src" / "opspilot_ai" / "server.py"

    async with Client(server_path) as client:
        await assert_server_contract(client)
