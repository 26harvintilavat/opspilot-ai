# MCP Tool Calling

## Definition

MCP tools are executable capabilities exposed by an MCP server to compatible clients.

An AI assistant can select a tool based on its name, description and input schema.

## Tool Discovery

The MCP client requests the available tools using the tools/list operation.

The server returns information about registered tools, including their names, descriptions and schemas.

## Tool Invocation

The client invokes a selected tool using the tools/call operation.

The server validates the input, executes the corresponding function and returns the result.

## Tool Registration

A Python function does not automatically become an MCP tool.

It must be registered with the FastMCP server.

## OpsPilot Implementation

The first OpsPilot tool is check_server_health.

It returns structured information indicating that the diagnostic tool has executed successfully.

The tool does not check AWS connectivity or infrastructure health.

## Important Design Principles

- Use descriptive tool names.
- Provide accurate tool descriptions.
- Define validated input and output schemas.
- Separate tool implementations from server initialization.
- Return structured and evidence-based results.
- Avoid exposing unnecessary sensitive information.

## Related Notes

- [[MCP-Architecture]]
- [[MCP-Transports]]
- [[Pydantic-Schemas]]
- [[ADR-004-MCP-Tool-Organization]]
