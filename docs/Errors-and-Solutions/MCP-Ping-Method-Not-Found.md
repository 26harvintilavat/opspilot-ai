# MCP Ping Method Not Found

## Date

2026-12-22

## Component

Phase 1.4 - FastMCP Server Initialization

## Status

Fix proposed - verification pending.

## Environment

- Python: 3.12.12
- FastMCP: 4.2.10
- MCP protocol: 2026-07-28
- pytest: 9.2.0
- pytest-asyncio: 1.5.0
- Operating system: Windows

## Error

```text
mcp.shared.exceptions.MCPError: Method not found
```

Both the in-memory and STDIO integration tests failed
when executing:

```python
await client.ping()
```

## Investigation

The server successfully initialized using STDIO.

Both integration tests reached the ping request and
received the same protocol error.

This indicated that the issue was with the requested MCP
method rather than a specific communication transport.

## Root Cause

The installed FastMCP environment negotiated the modern
2026-07-28 MCP protocol.

The legacy ping method is not supported by this revision.

The original test assumed that ping was available.

## Proposed Solution

Replace ping-based verification with tool discovery:

```python
async with Client(mcp) as client:
    tools = await client.list_tools()
    assert tools == []
```

An empty tool list is expected because OpsPilot does not
yet expose any registered MCP tools.

## Additional Warning 1 - STDIO Transport

The original test used:

```python
Client(str(server_path))
```

String-based local transport inference is deprecated in
the installed FastMCP version.

Use the Path object directly:

```python
Client(server_path)
```

## Additional Warning 2 - Asyncio Fixture Scope

The pytest-asyncio configuration did not explicitly define
the default event loop scope for asynchronous fixtures.

Add the following setting:

```toml
asyncio_default_fixture_loop_scope = "function"
```

## Verification

- [ ] In-memory MCP test passes
- [ ] STDIO MCP test passes
- [ ] Package import test passes
- [ ] Ruff checks pass
- [ ] Original warnings resolved

## Key Learnings

- Framework methods may change between versions.
- Protocol errors do not always indicate server startup
  or communication failures.
- Comparing failures across different transports helps
  isolate the actual cause.
- Automated tests must reflect supported protocol behavior.
- Dependency documentation and upstream issues are useful
  debugging resources.
- Downgrading dependencies should not be the first response
  to a compatibility problem.

## Reference

https://github.com/modelcontextprotocol/python-sdk/issues/3273

## Related Notes

- [[MCP-Architecture]]
- [[MCP-Transports]]
- [[ADR-002-FastMCP]]
