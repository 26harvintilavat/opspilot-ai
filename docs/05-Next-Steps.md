# Next Steps

## Current Project

OpsPilot AI MCP Server

## Current Phase

Phase 1 - Foundation

## Last Completed Component

1.4 - FastMCP Server Initialization

## Upcoming Component

1.5 - Configuration, Logging and Exception Handling

## Objectives

- Implement centralized application settings.
- Use Pydantic Settings for environment-based configuration.
- Create an environment variable template.
- Implement application logging.
- Ensure logging is compatible with STDIO transport.
- Implement custom application exceptions.
- Add automated configuration and logging tests.

## Expected Implementation Files

- src/opspilot_ai/core/config.py
- src/opspilot_ai/core/logging.py
- src/opspilot_ai/core/exceptions.py
- .env.example

## Development Constraints

- Follow modular layered architecture.
- Never hardcode sensitive credentials.
- Keep infrastructure permissions read-only.
- Avoid unrelated feature implementation.
- Test every component before committing.
- Preserve MCP protocol communication.

## Current Git Branch

feature/foundation

## Blockers

None after successful Phase 1.4 verification.

## Related Notes

- [[02-Project-Roadmap]]
- [[03-Architecture]]
- [[04-Progress]]
- [[Phase-01-Foundation]]
