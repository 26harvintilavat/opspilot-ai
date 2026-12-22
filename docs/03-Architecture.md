# System Architecture

## High-Level Architecture

```mermaid
flowchart TD
    A[ChatGPT or Claude] <-->|MCP| B[FastMCP Server]
    B --> C[MCP Tool Layer]
    C --> D[Service Layer]
    D --> E[Integration Layer]
    E --> F[AWS APIs]
    E --> G[GitHub APIs - Optional]
```

## Architecture Style

Modular monolith with layered architecture.

## Layer Responsibilities

- Tools: MCP interface
- Services: Business logic
- Integrations: External API communication
- Schemas: Data validation
- Core: Shared configuration and infrastructure

## Related Decisions

- [[ADR-001-Modular-Monolith]]
- [[ADR-002-FastMCP]]
