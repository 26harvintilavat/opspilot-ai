# Configuration Validation Experiment

## Objective

Verify that application behavior can be configured externally and that invalid configuration is rejected before server startup.

## Experiment 1 - Environment Configuration

Change OPSPILOT_ENVIRONMENT in the .env file from development to production.

Expected result:

The server startup log reports the production environment without requiring source code changes.

## Experiment 2 - Invalid Logging Level

Set OPSPILOT_LOG_LEVEL to INVALID.

Expected result:

Pydantic rejects the unsupported value.

The application raises ConfigurationError, logs a safe diagnostic message and exits with status code 2.

## Conclusion

External configuration improves application flexibility.

Validation prevents invalid settings from entering the application.

Fail-fast behavior prevents the MCP server from running with an invalid configuration.

## Verification

Verify both experiments locally before marking this note as confirmed.

## Related Notes

- [[Configuration-Management]]
- [[Exception-Handling]]
