# Application Logging

## Definition

Application logging records operational events to help developers understand, monitor and debug application behavior.

## Logging Levels

- DEBUG: Detailed diagnostic information.
- INFO: Normal application activity.
- WARNING: Recoverable unexpected conditions.
- ERROR: Failed operations.
- CRITICAL: Severe application failures.

## Logging Components

### Logger

Receives and categorizes log messages.

### Handler

Determines the destination of log messages.

### Formatter

Defines how log messages are displayed.

## OpsPilot Implementation

OpsPilot uses Python's standard logging library with a named application logger.

The configured format contains:

- Timestamp.
- Severity level.
- Logger name.
- Message.

## STDIO Constraint

MCP protocol messages use stdout.

Application logs must use stderr to prevent diagnostic messages from interfering with STDIO communication.

## Idempotent Configuration

Existing application log handlers are replaced during logging configuration to prevent duplicate messages.

## Security Considerations

Application logs must not contain:

- AWS secret access keys.
- Authentication tokens.
- Passwords.
- Sensitive customer information.
- Unnecessarily detailed raw request or response data.

## Related Notes

- [[MCP-Transports]]
- [[Configuration-Management]]
- [[ADR-003-Core-Infrastructure]]
