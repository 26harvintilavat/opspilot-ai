
from pathlib import Path

from fastmcp import Client

from opspilot_ai.server import mcp


async def test_server_in_memory() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()

        assert tools == []


async def test_server_stdio() -> None:
    project_root = Path(__file__).resolve().parents[2]
    server_path = project_root / "src" / "opspilot_ai" / "server.py"

    async with Client(server_path) as client:
        tools = await client.list_tools()

        assert tools == []
