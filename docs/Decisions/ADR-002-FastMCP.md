# ADR-002 - FastMCP Framework and STDIO Transport

## Status

Accepted

## Date

2026-12-22

## Context

OpsPilot requires a reliable MCP server that exposes AWS cloud operations capabilities to compatible AI applications.

The project must be completed within approximately two weeks while maintaining testability, maintainability and clear architectural boundaries.

## Alternatives Considered

### Alternative 1 - Manual MCP Implementation

Implement protocol communication, request handling and capability registration manually.

Advantages:

- Complete control over implementation.
- Deep understanding of protocol internals.

Disadvantages:

- Longer development time.
- Higher implementation complexity.
- Greater risk of protocol compatibility problems.

### Alternative 2 - Official MCP Python SDK

Build the server using the official MCP Python SDK.

Advantages:

- Direct access to MCP protocol capabilities.
- Greater control over lower-level implementation.

Disadvantages:

- May require additional implementation effort for application-specific abstractions.

### Alternative 3 - Standalone FastMCP

Use the FastMCP framework to expose Python functions as MCP capabilities.

Advantages:

- Faster server development.
- Convenient tool registration.
- Automatic schema generation.
- Client utilities for automated testing.
- Support for local and remote transports.

Disadvantages:

- Additional framework dependency.
- Some protocol details are abstracted.
- Framework and protocol changes require compatibility monitoring.

## Decision

Use standalone FastMCP as the primary MCP framework.

Use STDIO as the initial transport for local development.

## Reasoning

FastMCP allows the project to focus on AWS integrations, operational business logic and evidence-based investigation instead of manually implementing protocol infrastructure.

STDIO avoids unnecessary networking and deployment complexity during early development.

## Trade-offs

We accept the additional framework dependency in exchange for faster development and simpler application-level implementation.

Remote access is postponed until the server is functional and tested.

## Future Considerations

- Authenticated Streamable HTTP transport.
- Remote MCP client integration.
- Framework and protocol compatibility testing.
- Secure deployment.

## Related Notes

- [[MCP-Architecture]]
- [[MCP-Transports]]
- [[ADR-001-Modular-Monolith]]
