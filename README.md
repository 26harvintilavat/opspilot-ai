# OpsPilot AI

**An evidence-driven, read-only AWS operations assistant built with the Model Context Protocol (MCP).**

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-FastMCP-5B4B8A)
![AWS](https://img.shields.io/badge/AWS-Boto3-FF9900?logo=amazonwebservices&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063)
![Testing](https://img.shields.io/badge/Testing-pytest%20%2B%20Ruff-2B7A78)
![Phase](https://img.shields.io/badge/Phase%202-AWS%20integration-blue)

OpsPilot AI connects MCP-compatible assistants, such as Claude Desktop, to AWS infrastructure through validated, structured tools. It enables developers and cloud operators to discover resources, inspect configuration, review monitoring data, and gather evidence for troubleshooting using natural language.

The current implementation is the **Phase 2 AWS integration baseline**, featuring **18 MCP tools**. The long-term goal is an intelligent cloud investigation system that combines live infrastructure evidence, deterministic diagnostics, agentic workflows, and operational knowledge retrieval.

> **Scope:** OpsPilot AI is currently a local, single-operator, read-only MCP server. Advanced incident reasoning, LangGraph orchestration, and RAG are planned, not implemented in this baseline.

## Why OpsPilot AI?

Investigating an AWS environment often requires switching between service consoles, running CLI commands, correlating resource identifiers, and interpreting monitoring data.

OpsPilot AI provides a unified interface for collecting this information through an MCP client, while keeping AWS authentication and access controls inside the server.

Example questions:

- Which EC2 instances exist in my configured region?
- Which EBS volumes and security groups are associated with an instance?
- Does a security group allow unrestricted inbound SSH?
- Is S3 bucket versioning enabled, and what public access protections are configured?
- What was an instance's CPU utilization over the last hour?
- Which CloudWatch alarms are currently in the ALARM state?

The project does not reproduce AWS services. Its focus is reliable tool integration, secure data retrieval, and a foundation for evidence-backed cloud investigations.

## Features

| Capability | Current implementation |
| --- | --- |
| AWS authentication | Named AWS CLI profile and STS caller identity verification |
| EC2 | Instance discovery, configuration, and status checks |
| Networking | VPCs, subnets, security groups, and unrestricted SSH detection |
| EBS | Volume discovery, encryption metadata, and instance attachments |
| S3 | General purpose bucket inventory, versioning, default encryption, and bucket-level public access settings |
| CloudWatch | Bounded historical CPU metrics and metric/composite alarm metadata |
| MCP | Typed tool contracts, local STDIO transport, and in-memory testing |
| Reliability | Reusable AWS clients, timeouts, retries, pagination, and structured error handling |

## Architecture

```mermaid
flowchart TD
    Host["Claude Desktop / MCP client"] <-->|"MCP over STDIO"| Server["FastMCP server"]
    Server --> Tools["MCP tools"]
    Tools --> Schemas["Pydantic input and output models"]
    Tools --> Services["AWS service layer"]
    Services --> Checks["Region and identity verification"]
    Checks --> Manager["AWSClientManager"]
    Services --> Manager
    Manager --> Session["Boto3 session / named AWS profile"]
    Session --> STS["STS"]
    Session --> EC2["EC2 / VPC / EBS"]
    Session --> S3["S3"]
    Session --> CW["CloudWatch"]
    Services --> Errors["Sanitized AWS error boundary"]
```

### Design decisions

- **Layered architecture:** MCP tools handle the interface; services contain AWS-specific logic; schemas define validated contracts.
- **Client lifecycle:** The server creates a reusable AWS client manager during startup and closes cached clients when the server shuts down.
- **Lazy initialization:** Server health checks can run without contacting AWS; AWS clients are created when required.
- **Scoped access:** AWS resource requests verify the configured IAM identity and allowed region before performing discovery.
- **Bounded responses:** List tools expose pagination rather than retrieving an unlimited inventory. CPU metrics use a restricted time window.
- **Explicit uncertainty:** Missing CPU measurements are not treated as zero, and bucket-level security settings are not represented as proof of effective accessibility.

## Available MCP tools

The Phase 2 baseline contains **18 registered tools**.

| Category | Tool | Purpose |
| --- | --- | --- |
| Health | `check_server_health` | Check MCP server responsiveness without contacting AWS |
| Connectivity | `check_aws_connection` | Verify AWS credentials and expected IAM identity |
| EC2 | `list_ec2_instances` | Discover instances with optional state filtering |
| EC2 | `get_ec2_instance` | Retrieve an instance's configuration |
| EC2 | `get_ec2_instance_status` | Retrieve system, instance, and available EBS status checks |
| Networking | `list_vpcs` | Discover virtual private clouds |
| Networking | `list_subnets` | Discover subnets, optionally filtered by VPC |
| Networking | `list_security_groups` | Discover security groups |
| Networking | `get_security_group` | Inspect ingress/egress rules and unrestricted SSH access |
| EBS | `list_ebs_volumes` | Discover volumes with optional state and encryption filters |
| EBS | `get_ebs_volume` | Retrieve volume details and attachments |
| EBS | `list_instance_volumes` | Retrieve volumes attached to an instance |
| S3 | `list_s3_buckets` | Discover general purpose buckets in the selected region |
| S3 | `get_s3_bucket_details` | Inspect versioning and default encryption algorithms |
| S3 | `get_s3_bucket_public_access` | Inspect bucket-level public access block and bucket policy status |
| CloudWatch | `get_ec2_cpu_utilization` | Retrieve five-minute CPU averages over a bounded time range |
| CloudWatch | `list_cloudwatch_alarms` | Discover metric and composite alarms, optionally filtered by state |
| CloudWatch | `get_cloudwatch_alarm` | Retrieve selected configuration and state for a named alarm |

## Tech stack

- **Python 3.12+** — application runtime
- **FastMCP** — MCP server and client integration
- **Boto3 / Botocore** — AWS SDK
- **Pydantic v2 / Pydantic Settings** — input validation, response models, and configuration
- **uv** — dependency management and reproducible environments
- **pytest / pytest-asyncio / pytest-cov** — automated tests and coverage
- **Ruff** — linting and formatting

## Getting started

### Prerequisites

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Git](https://git-scm.com/downloads)
- [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) — version 2.32.0 or later for the documented console-login flow
- An AWS account and a dedicated, appropriately scoped IAM user for live AWS testing

Claude Desktop is optional for development; automated tests do not require a live AWS account or an LLM API key.

### 1. Clone and install

```powershell
git clone https://github.com/26harvintilavat/opspilot-ai.git
cd opspilot-ai
uv sync --locked
```

### 2. Configure AWS access

Use a dedicated IAM user (for example, `opspilot-dev`), not the AWS root account. An authorized administrator must configure the read-only AWS permissions before live testing.

The documented local workflow uses browser-based AWS CLI login and temporary credentials.

```powershell
aws configure set region eu-central-1 --profile opspilot
aws login --profile opspilot
aws sts get-caller-identity --profile opspilot
```

Sign in with the intended IAM user. If using `aws login`, the IAM identity also needs the appropriate AWS sign-in permissions, such as the AWS-managed `SignInLocalDevelopmentAccess` policy. See [AWS local development authentication](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html).

### 3. Configure the application

Copy the supplied example configuration:

```powershell
Copy-Item .env.example .env
```

On Linux or macOS, use `cp .env.example .env` instead.

Edit the local `.env` file:

```dotenv
OPSPILOT_ENVIRONMENT=development
OPSPILOT_LOG_LEVEL=INFO

OPSPILOT_AWS_PROFILE=opspilot
OPSPILOT_AWS_REGION=eu-central-1
OPSPILOT_AWS_ALLOWED_REGIONS='["eu-central-1"]'

OPSPILOT_AWS_CONNECT_TIMEOUT=5
OPSPILOT_AWS_READ_TIMEOUT=15
OPSPILOT_AWS_TOTAL_MAX_ATTEMPTS=3

OPSPILOT_AWS_EXPECTED_PRINCIPAL_ARN=arn:aws:iam::123456789012:user/opspilot-dev
```

Replace the example ARN with the exact IAM user ARN returned by STS. The account number shown above is a placeholder.

The default region must appear in the allowed region list. Update the IAM policy accordingly if you intentionally change the region scope.

No AWS access keys should be stored in this file or committed to Git. The server uses the locally configured AWS profile.

### 4. Run the MCP server

From the repository root:

```powershell
uv run --locked opspilot-ai
```

The server communicates over STDIO; it does not start an HTTP application or web dashboard. Operational logs are written to standard error.

For interactive development, open the MCP Inspector:

```powershell
uv run fastmcp dev inspector src/opspilot_ai/server.py
```

Connect to the server in the Inspector and begin with `check_server_health` and `check_aws_connection`.

### 5. Connect Claude Desktop (optional)

For a local Windows setup, open Claude Desktop's developer configuration file:

```text
%APPDATA%\Claude\claude_desktop_config.json
```

Find the absolute path to `uv.exe`:

```powershell
(Get-Command uv).Source
```

Add an MCP server entry using your actual executable and repository paths:

```json
{
  "mcpServers": {
    "opspilot-ai": {
      "command": "C:\\path\\to\\uv.exe",
      "args": [
        "--directory",
        "D:\\opspilot-ai",
        "run",
        "--locked",
        "opspilot-ai"
      ]
    }
  }
}
```

If other MCP servers are already configured, merge this entry into the existing `mcpServers` object rather than overwriting them.

The working directory matters because OpsPilot AI loads `.env` from the project's directory. Completely restart Claude Desktop after saving the configuration.

## Example usage

Start with a connectivity check:

> Verify my AWS connection and confirm that the configured IAM identity is authenticated.

Inspect infrastructure:

> List EC2 instances in Frankfurt, then inspect the EBS volumes and security groups attached to one instance.

Inspect storage:

> List my S3 buckets and check their versioning, default encryption, and bucket-level public access settings.

Investigate performance:

> Retrieve the last 60 minutes of CPU utilization for this instance, and show relevant CloudWatch alarm information. Clearly distinguish missing measurements from actual observations.

Example structured response from `check_server_health`:

```json
{
  "server": "OpsPilot AI",
  "status": "ok",
  "aws_checked": false
}
```

This response indicates that the MCP server is responding. It does **not** establish AWS connectivity or application health.

Resource tools return structured success or error results. For expected AWS failures, inspect the application's `status`, `error_code`, and `message` fields rather than assuming protocol-level success means AWS succeeded.

## Security and access model

The Phase 2 server exposes no resource creation, modification, or deletion tools. Use a dedicated, least-privilege IAM identity with MFA as appropriate, and restrict access to the intended account and regions.

The following data-access permissions are required by the implemented AWS operations. This reference is not a complete IAM policy: the administrator must configure resource and region conditions appropriately and verify effective permissions.

| AWS service | Required read operations |
| --- | --- |
| STS | `sts:GetCallerIdentity` (identity verification; AWS does not require an explicit allow for this action) |
| EC2 / VPC / EBS | `ec2:DescribeInstances`, `ec2:DescribeInstanceStatus`, `ec2:DescribeVpcs`, `ec2:DescribeSubnets`, `ec2:DescribeSecurityGroups`, `ec2:DescribeVolumes` |
| S3 | `s3:ListAllMyBuckets`, `s3:GetBucketLocation`, `s3:GetBucketVersioning`, `s3:GetEncryptionConfiguration`, `s3:GetBucketPublicAccessBlock`, `s3:GetBucketPolicyStatus` |
| CloudWatch | `cloudwatch:GetMetricData`, `cloudwatch:DescribeAlarms` |

Key safeguards:

- Exact expected IAM user ARN and account verification using STS.
- Configured AWS region allowlist; S3 bucket details also verify the actual bucket region and expected bucket owner.
- Explicit SDK connection/read timeouts and bounded retry configuration.
- Sanitized AWS integration failures; no raw credential material in tool responses.
- No S3 object listing, downloads, uploads, or deletion.
- No EC2 lifecycle changes or CloudWatch alarm modification.

Application checks complement IAM; they do not replace it. A broadly privileged AWS profile would weaken the security boundary. Tool responses may contain infrastructure metadata, so share only with authorized MCP hosts.

### Cost awareness

Automated tests use mocked AWS clients. Live AWS requests and resources can generate charges, including CloudWatch metric data queries. Stopping an EC2 instance does not necessarily eliminate storage or monitoring costs. Review [Amazon CloudWatch pricing](https://aws.amazon.com/cloudwatch/pricing/) and your AWS budget before live experiments.

## Testing and development

Run from the repository root:

```powershell
uv run pytest
uv run pytest tests/unit -v
uv run pytest tests/integration -v
uv run pytest --cov=opspilot_ai --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
```

The automated test strategy covers:

| Level | Coverage |
| --- | --- |
| Unit | Input validation, service behavior, AWS error classification, and response mapping |
| Integration | All 18 tool registrations in memory and STDIO; invocation contracts for 16 AWS resource tools using mocked clients |
| Security regression | Unauthorized regions, unexpected IAM identities, invalid inputs, and sanitized error responses |
| Multi-tool | EC2 discovery followed by EBS, security group, and CPU evidence collection |
| Manual smoke testing | AWS CLI, MCP Inspector, and Claude Desktop with a scoped AWS identity |

Tests verify server lifecycle and client cleanup. No live cloud resources are required for the mocked integration scenarios.

## Repository layout

```text
opspilot-ai/
├── src/
│   └── opspilot_ai/
│       ├── core/                 # Settings, logging, and domain errors
│       ├── integrations/aws/     # Boto3 session, client lifecycle, errors
│       ├── schemas/aws/          # Typed AWS queries and results
│       ├── services/aws/         # AWS discovery and monitoring logic
│       ├── tools/aws/            # MCP-facing AWS tool definitions
│       ├── tools/health.py       # Local MCP server health
│       └── server.py             # FastMCP registration and entry point
├── tests/
│   ├── unit/                     # Isolated service and core tests
│   └── integration/              # MCP contract and workflow tests
├── docs/                         # Development documentation
├── .env.example                  # Example settings (no real secrets)
├── pyproject.toml
├── uv.lock
└── README.md
```

## Current limitations

- Local STDIO integration only; no remotely authenticated multi-tenant server.
- Focused AWS service coverage, not a complete AWS inventory.
- CPU history is limited to one EC2 metric, 5-minute aggregation and up to 24 hours per request. Partial or missing data must be interpreted accordingly.
- S3 exposure inspection covers bucket-level configuration and policy status, not a complete effective access audit involving account-level settings, ACLs, or access points.
- CloudWatch alarm details expose selected fields; full alarm history, log queries, metric math, and composite rule interpretation are not included.
- No autonomous root-cause engine, operational RAG, server-side LLM, or automated remediation in the current implementation.
- A healthy MCP server or an EC2 running state alone does not establish application health.

## Roadmap

| Phase | Focus | Status |
| --- | --- | --- |
| 1 | Project foundation | Complete |
| 2 | AWS integration and MCP testing | Implemented |
| 3 | CloudWatch monitoring and observability | Planned |
| 4 | Infrastructure intelligence and incident investigation | Planned |
| 5 | LangGraph agentic investigation engine | Planned |
| 6 | Advanced operational RAG | Planned |
| 7 | GitHub integration and deployment correlation | Planned |
| 8 | Security and cost intelligence | Planned |
| 9 | AI evaluation, reliability, and security | Planned |
| 10 | Human-in-the-loop controlled remediation | Optional future scope |
| 11 | Production deployment and release | Planned |

The next milestone develops richer observability and evidence collection. Later phases will introduce deterministic diagnostics, bounded agentic workflows, retrieval of operational runbooks, and evidence-backed reports.

Any future remediation capability would require a separate authorization and human-approval boundary. The Phase 2 server remains read-only.

## Author

**Harvin Tilavat** — AI/ML & Backend Engineering

[GitHub](https://github.com/26harvintilavat) · [Portfolio](https://portfolio.harvin.online)

---

Built as a hands-on AI engineering project exploring MCP, AWS infrastructure, secure backend design, and reliable agentic cloud operations.
