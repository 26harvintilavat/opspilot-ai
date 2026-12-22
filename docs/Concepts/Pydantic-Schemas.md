# Pydantic Schemas

## Definition

Pydantic models define the expected structure and types of application data.

They support validation, serialization and JSON schema generation.

## Dictionary vs Pydantic Model

A dictionary provides a flexible data structure without a predefined validation contract.

A Pydantic model explicitly defines fields and their expected types.

## OpsPilot Implementation

The ServerHealth model defines the response structure for the first diagnostic MCP tool.

Fields:

- server: Name of the MCP server.
- status: Successful diagnostic invocation status.
- aws_checked: Whether AWS connectivity was checked.

## Benefits

- Predictable response structure.
- Type validation.
- Automatically generated JSON schemas.
- Easier automated testing.
- Clear communication contracts.

## Pydantic BaseModel vs BaseSettings

BaseModel is used for application data models and response schemas.

BaseSettings is used for application configuration loaded from environment variables and other configuration sources.

## Related Notes

- [[Configuration-Management]]
- [[MCP-Tool-Calling]]
