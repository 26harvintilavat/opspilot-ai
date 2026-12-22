# MCP Tool Registration Experiment

## Objective

Understand the difference between implementing a Python function and registering it as an MCP tool.

## Initial Implementation

The check_server_health function is defined in a separate tool module and registered with the FastMCP server.

## Experiment

Temporarily remove check_server_health from the server's tool registration.

Execute the direct unit test and MCP integration tests.

## Expected Results

The unit test passes because the underlying Python function remains available.

The integration tests fail because the MCP client cannot discover the unregistered tool.

## Conclusion

Tool implementation and tool registration are separate responsibilities.

A function can execute successfully at the application level without being exposed through MCP.

## Final Implementation

Restore the tool registration and rerun the complete test suite.

## Verification

Confirm the actual experimental results locally.

## Related Notes

- [[MCP-Tool-Calling]]

- [[ADR-004-MCP-Tool-Organization]]
