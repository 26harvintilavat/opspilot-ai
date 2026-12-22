# Exception Handling

## Definition

Exception handling is the process of identifying, representing and responding to runtime failures.

## Problem with Generic Exceptions

Generic exceptions make it difficult to distinguish different failure conditions and implement targeted recovery behavior.

Returning None for every failure can also make errors indistinguishable from valid empty results.

## OpsPilot Exception Hierarchy

- Exception
  - OpsPilotError
    - ConfigurationError
    - IntegrationError

OpsPilotError is the base class for expected application errors.

ConfigurationError represents invalid application configuration.

IntegrationError is reserved for failures communicating with external services.

## Fail-Fast Behavior

Invalid startup configuration prevents the MCP server from starting.

The application emits a safe diagnostic message and exits with a non-zero exit code.

## Security

Detailed exceptions may contain sensitive data.

Application errors should provide useful diagnostic information without exposing secrets or unnecessary internal details.

## Related Notes

- [[Configuration-Management]]
- [[Application-Logging]]
- [[ADR-003-Core-Infrastructure]]
