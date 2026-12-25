# Configuration Management

## Definition

Configuration management separates application settings from application implementation.

It allows the same codebase to operate in different environments without requiring source code modifications.

## Implementation in OpsPilot

OpsPilot uses Pydantic Settings to load and validate configuration from environment variables and a local .env file.

The centralized configuration module is located at src/opspilot_ai/core/config.py.

## Configuration Sources

In descending priority among the configured sources:

1. Explicit constructor arguments.
2. Environment variables.
3. Dotenv file.
4. Default values.

## Environment Variable Prefix

OpsPilot uses the OPSPILOT\_ prefix to distinguish application settings from unrelated environment variables.

## Validation

Python Literal types restrict configuration values to supported choices.

Invalid configuration raises ConfigurationError and prevents server startup.

## Configuration Files

- .env: Local application configuration.
- .env.example: Version-controlled configuration template.

The actual .env file must not be committed to Git.

## Benefits

- Centralized settings.
- Type validation.
- Environment-specific configuration.
- Easier deployment and testing.
- Early detection of invalid settings.

## Limitations

The initial dotenv configuration is resolved relative to the working directory. Remote and desktop client integrations must supply the appropriate environment or working directory.

## Related Notes

- [[ADR-003-Core-Infrastructure]]
- [[Exception-Handling]]
- [[Application-Logging]]
