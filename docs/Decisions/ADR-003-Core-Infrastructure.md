# ADR-003 - Core Application Infrastructure

## Status

Accepted

## Context

OpsPilot requires centralized and reusable infrastructure for configuration, logging and exception handling.

These capabilities will be required by the MCP server, AWS integrations and application services.

## Alternatives Considered

### Configuration

- Hardcoded constants.
- Direct environment variable access with os.getenv().
- Pydantic Settings.

### Logging

- Print statements.
- Python standard logging.
- Third-party logging frameworks.

### Exceptions

- Returning None for failures.
- Generic Python exceptions.
- Custom application exception hierarchy.

## Decision

- Use Pydantic Settings for configuration.
- Use Python standard logging.
- Direct application logs to stderr.
- Use a named OpsPilot logger.
- Introduce custom application exceptions.

## Reasoning

Pydantic Settings provides typed and validated configuration.

Python standard logging satisfies the current requirements without introducing additional dependencies.

Stderr logging protects MCP protocol communication over stdout.

Custom exceptions allow predictable application failures to be identified and handled consistently.

## Trade-offs

- Configuration validation may prevent startup when settings are incorrect.
- A framework-specific settings dependency must be maintained.
- Text-formatted logging will require additional work if machine-readable JSON logging becomes necessary.

## Future Considerations

- AWS integration-specific exceptions.
- Secret redaction safeguards.
- Correlation identifiers.
- Structured JSON logging, if required.
- Remote server configuration and observability.

## Related Notes

- [[Configuration-Management]]
- [[Application-Logging]]
- [[Exception-Handling]]
- [[ADR-002-FastMCP]]
