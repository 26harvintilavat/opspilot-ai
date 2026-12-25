# ADR-004 - MCP Tool Organization

## Status

Accepted

## Context

OpsPilot will expose multiple cloud operations tools.

Defining every tool directly inside server.py would increase coupling and make the server harder to maintain and test.

## Alternatives Considered

### Alternative 1 - Inline Tool Definitions

Define and decorate tools directly within server.py.

Advantages:

- Simple initial implementation.
- Fewer files.

Disadvantages:

- Increased server module complexity.
- Reduced separation of responsibilities.

### Alternative 2 - Separate Tool Modules

Implement tools within the tools package and register them during server initialization.

Advantages:

- Independent tool testing.
- Clear architectural boundaries.
- Easier maintenance and extension.

Disadvantages:

- Additional modules.
- Central registration must be maintained.

## Decision

Use separate tool modules and register their functions with the FastMCP server.

Use Pydantic models for structured tool responses.

## Reasoning

This approach aligns with the modular monolith architecture and supports independent testing without introducing distributed system complexity.

## Related Notes

- [[ADR-001-Modular-Monolith]]
- [[MCP-Tool-Calling]]
- [[Pydantic-Schemas]]
