# Next Steps

## Current Project

OpsPilot AI MCP Server

## Last Completed Phase

Phase 1 - Foundation

## Upcoming Phase

Phase 2 - AWS EC2 Integration

## First Component

2.1 - AWS Configuration and Restricted IAM Permissions

## Objectives

- Understand AWS programmatic access.
- Understand IAM identities, policies and roles.
- Configure a dedicated AWS profile.
- Use temporary credentials where possible.
- Establish narrowly scoped read-only permissions.
- Verify authorized AWS account access.
- Prepare Boto3 integration.

## Development Constraints

- Do not use AWS root credentials.
- Do not grant administrator permissions.
- Do not hardcode AWS secrets.
- Do not modify existing course infrastructure.
- Keep AWS operations read-only.
- Monitor existing AWS budgets.

## Branch Strategy

Complete and merge feature/foundation into main.

Create feature/aws-integration from the updated main branch before starting Phase 2.

## Related Notes

- [[02-Project-Roadmap]]
- [[03-Architecture]]
- [[04-Progress]]
