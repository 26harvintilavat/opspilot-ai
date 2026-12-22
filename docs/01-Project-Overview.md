# Project Overview

## Project Name

OpsPilot AI

## Problem Statement

Cloud engineers manually inspect AWS infrastructure,
metrics and logs to investigate operational incidents.

## Proposed Solution

Build a custom MCP server that allows compatible AI
assistants to retrieve AWS operational evidence,
investigate incidents and recommend solutions.

## V1 Scope

- AWS EC2 discovery
- EC2 health monitoring
- CloudWatch metrics
- CloudWatch alarms
- Application log analysis
- Evidence-based incident investigation
- Read-only remediation recommendations
- MCP client integration

## Optional Integrations

- GitHub
- S3

## Technology Stack

- Python 3.12
- FastMCP
- Boto3
- Pydantic
- uv
- pytest
- Ruff
- Docker

## Out of Scope

- Separate frontend
- Autonomous infrastructure modifications
- Multi-tenant SaaS
- Persistent database
