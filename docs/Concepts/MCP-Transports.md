# MCP Transports

## What is a Transport?

A transport defines how messages are exchanged between an MCP client and an MCP server.

## STDIO Transport

STDIO stands for Standard Input and Output.

In local MCP integrations, the client can launch the server as a subprocess and communicate with it through input and output streams.

### Advantages

- Simple local execution.
- No HTTP endpoint required.
- No network hosting required.
- Suitable for local development and testing.

### Limitations

- Primarily used for local process communication.
- Not directly accessible as a remote HTTP service.
- Standard output must be reserved for protocol communication.

## Streamable HTTP Transport

Streamable HTTP allows MCP clients to communicate with a server through an HTTP endpoint.

### Advantages

- Supports remote access.
- Server can run independently of the client.
- Suitable for hosted MCP integrations.

### Limitations

- Requires networking and deployment configuration.
- Remote access requires appropriate authentication and authorization.
- Hosting may introduce infrastructure costs.

## OpsPilot Transport Strategy

We will initially use STDIO because our priority is developing and testing the MCP server locally.

Authenticated Streamable HTTP transport will be considered when preparing OpsPilot for remote integrations, including compatible ChatGPT configurations.

## Logging Consideration

For STDIO-based MCP servers, diagnostic logs should be directed to stderr rather than stdout.

Writing unrelated application output to stdout may interfere with MCP protocol messages.

## Related Notes

- [[MCP-Architecture]]
- [[ADR-002-FastMCP]]
