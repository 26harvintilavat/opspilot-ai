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

## Current MCP Tool Architecture

```mermaid
flowchart TD
    A[MCP Client] <--> B[FastMCP Server]
    B --> C[Health Check Tool]
    C --> D[Pydantic Response Schema]
    D --> E[Structured Result]
    E --> A
    B -.-> F[Configuration]
    B -.-> G[Logging]
    B -.-> H[Exception Handling]
```

Tools are implemented in separate modules and registered
during server construction.

The initial health check demonstrates protocol-level tool
execution without requiring external infrastructure.

AWS services will be integrated during Phase 2.

## Related Decisions

- [[ADR-004-MCP-Tool-Organization]]
