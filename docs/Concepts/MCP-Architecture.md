# MCP Architecture

## What is MCP?

MCP stands for Model Context Protocol. It is a standardized protocol that enables AI applications to communicate with external tools, services and information sources.

Without MCP, developers may need to build separate custom integrations for different AI applications.

MCP provides a common communication interface between compatible AI applications and external systems.

## Main Components

### MCP Host

The MCP host is the application through which the user interacts with an AI model.

Examples:

- ChatGPT
- Claude Desktop
- Codex CLI

The host coordinates the AI model and its MCP connections.

### MCP Client

The MCP client manages communication between the host and an MCP server.

Responsibilities:

- Establish communication with the server.
- Discover available capabilities.
- Send tool requests.
- Receive tool execution results.

### MCP Server

The MCP server exposes external capabilities to compatible AI applications.

Responsibilities:

- Register available tools.
- Validate incoming requests.
- Execute application logic.
- Communicate with external systems.
- Return structured results.

OpsPilot AI is our custom MCP server.

## MCP Capabilities

### Tools

Tools are executable functions that an AI assistant can invoke.

OpsPilot examples:

- List EC2 instances.
- Retrieve CloudWatch metrics.
- Search application logs.
- Investigate infrastructure incidents.

### Resources

Resources provide contextual information that clients can retrieve.

Potential OpsPilot examples:

- Infrastructure documentation.
- Operational runbooks.
- Service information.

### Prompts

Prompts provide reusable interaction templates for common workflows.

Potential OpsPilot examples:

- Investigate an unhealthy EC2 instance.
- Generate an incident investigation report.

## How OpsPilot Uses MCP

1. The user asks an AI assistant a cloud operations question.
2. The assistant determines which tools are required.
3. The MCP client sends requests to OpsPilot.
4. OpsPilot retrieves authorized information from AWS.
5. OpsPilot returns structured evidence.
6. The AI assistant analyzes the evidence and responds.

## Important Design Principle

OpsPilot does not need its own LLM initially.

The connected AI assistant handles natural-language reasoning, while OpsPilot handles reliable tool execution and evidence collection.

## Related Notes

- [[MCP-Transports]]
- [[ADR-002-FastMCP]]
- [[03-Architecture]]
