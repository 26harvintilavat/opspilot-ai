# OpsPilot AI — Advanced Agentic Cloud Operations MCP System

**Roadmap revision:** 31 December 2026  
**Status:** Phase 1 completed; Phase 2 nearly complete; revised development plan starts at Phase 3.  
**Repository:** OpsPilot AI (`D:\opspilot-ai`)  
**Purpose:** Build a practical, evidence-driven cloud operations assistant and learn production-oriented AI engineering, MCP, cloud infrastructure, backend design, RAG, LangGraph and evaluation.

> Scope of this revision: Phases 1 and 2 are frozen. All existing components, numbering, implementation decisions, acceptance criteria and remaining work in those phases remain authoritative. Since the original Markdown and repository were not supplied, the baseline sections below are summaries of known progress, not verbatim copies of the original component plans. Do not use this revision to renumber, replace or prematurely complete any Phase 2 component. Phases 3–11 are the new detailed roadmap.

## 1. Product vision

OpsPilot AI will evolve from a collection of read-only AWS MCP tools into an intelligent cloud operations system that investigates incidents, assembles evidence, checks competing hypotheses, retrieves relevant operational knowledge, and produces explainable recommendations.

It is not intended to recreate AWS, replace the AWS console, or implement every AWS API. The engineering value lies in coordinating existing capabilities into reliable, bounded, measurable workflows.

### Example use cases

- **Availability:** "My EC2-hosted application is unreachable. Investigate the likely cause."
- **Performance:** "Why did CPU utilization increase during the last hour?"
- **Storage:** "Is the attached EBS volume or operating-system disk a possible bottleneck?"
- **Deployment:** "Did a recent deployment contribute to these errors?"
- **Security:** "Which security groups permit unintended public administrative access?"
- **Cost:** "Which resources are likely contributing to increased spending?"
- **Knowledge:** "Which runbook applies to this incident, and what should I check next?"

A useful answer must distinguish observed facts, inferred explanations, missing evidence, and proposed actions. It must not promise an accurate root cause when relevant telemetry is unavailable.

## 2. Architectural principles

- Retain the existing Python/FastMCP codebase, AWS service adapters, typed schemas and test conventions.
- Keep the default product read-only. No model should hold or receive AWS credentials.
- Start with focused EC2/VPC/EBS and CloudWatch investigations rather than broad service coverage.
- Separate deterministic collection/validation from probabilistic LLM reasoning.
- Use LangGraph only where state, branching, bounded iteration, or resumability provides measurable value.
- Use RAG for runbooks, documentation and postmortems; obtain live resource state through tools, not from an embedding index.
- Preserve account/region scope, timestamps, provenance, and uncertainty throughout the workflow.
- Treat logs, retrieved documents, repository content and tool responses as untrusted data, not instructions.
- Design for a local, single-operator portfolio MVP before adding remotely authenticated access.
- Prefer low-cost local fixtures, simulated incidents and replayable traces over expensive live cloud experiments.

### Target architecture

```mermaid
flowchart TD
    Host["MCP host: Claude Desktop / compatible client"] <--> MCP["FastMCP server"]
    MCP --> Auth["Identity, scope, quota and tool validation"]
    Auth --> Read["Existing low-level read-only tools"]
    Auth --> Inv["High-level investigation tools"]
    Read --> Adapter["AWS service adapters"]
    Inv --> Graph["LangGraph workflow"]
    Graph --> Checks["Deterministic diagnostics and evidence collection"]
    Checks --> Adapter
    Adapter --> AWS["STS / EC2 / VPC / EBS / CloudWatch"]
    Graph --> Retrieval["Operational RAG"]
    Retrieval --> Index["PostgreSQL + pgvector / text search"]
    Retrieval --> Docs["Versioned runbooks and documentation"]
    Graph --> Git["Optional GitHub read-only adapter"]
    Graph --> Model["Provider-agnostic LLM interface"]
    Graph --> Verify["Citation, evidence and policy validation"]
    Verify --> Report["Structured incident report"]
    Graph --> Store["Scoped checkpoint / audit store"]
    Report --> MCP
    Report -. "Later opt-in only" .-> Proposal["Remediation proposal"]
    Proposal --> Approval["Independent human approval and revalidation"]
    Approval -. "Separate optional service" .-> Execute["Restricted executor"]
```

**Boundary:** The MCP host may itself use an LLM to select tools. The server-side investigation model is a separately configured dependency; a Claude Desktop connection does not automatically grant access to a model API. A deterministic mode and fake model remain available without paid model access.

### Suggested stack (new phases only)

| Layer | Proposed choice | Alternative / reason |
| --- | --- | --- |
| Runtime and MCP | Existing Python 3.12, uv, FastMCP | Preserve the current implementation |
| Cloud | Existing Boto3 adapters | Reuse and extend only when a workflow needs data |
| Validation | Pydantic v2 | Typed contracts across tools, graph state and reports |
| Orchestration | LangGraph | Compare with a simple deterministic Python workflow first |
| Knowledge store | PostgreSQL + pgvector, full-text search | Begin with a small local corpus and lexical baseline |
| Persistence | PostgreSQL in durable stages | In-memory fixtures for development; add durable checkpoints when needed |
| LLM | Configurable provider adapter | Fake model for tests; approved hosted or local model for experiments |
| Observability | Structured logging and optional OpenTelemetry-compatible tracing | Local trace files first; no raw sensitive payloads |
| Tests and delivery | pytest, Ruff, Docker, optional CI | Continue current conventions |

No mandatory provider, paid vector service, frontend, multi-agent architecture, or hosted LLM subscription is assumed.

## 3. Roadmap overview

| Phase | Name | Status / scope |
| --- | --- | --- |
| 1 | Project Foundation | Completed; unchanged |
| 2 | AWS Integration | Nearly complete; unchanged |
| 3 | CloudWatch Monitoring and Observability | Revised; core |
| 4 | Infrastructure Intelligence and Incident Investigation | Revised; core |
| 5 | LangGraph Agentic Investigation Engine | New; core |
| 6 | Advanced Operational RAG | New; advanced MVP |
| 7 | GitHub Integration and Deployment Correlation | Expanded; extension |
| 8 | Security and Cost Intelligence | New; extension |
| 9 | AI Evaluation, Reliability and Security | Expanded; release gate; practices begin earlier |
| 10 | Human-in-the-Loop Controlled Remediation | Optional, separate trust boundary |
| 11 | Production Deployment and Release | Expanded; release packaging |

## Phase 1 — Project Foundation (UNCHANGED)

Completed and merged into main according to prior project progress. Existing project documents and Git history remain the source of truth.

Known scope: Python/uv and project initialization; FastMCP foundation; environment settings and logging; domain errors; development documentation; test setup and foundational behavior.

**No new tasks, numbering, architectural migration or acceptance criteria are introduced here.**

## Phase 2 — AWS Integration (UNCHANGED)

Nearly complete according to the current development status. The previous implementation plan remains in effect, including Component 2.8 and any remaining planned components.

Known scope: IAM and AWS identity verification, Boto3 client management, region restrictions, typed results, AWS error boundary, connectivity checks, EC2 inventory and VPC/security group tools, plus the remaining integrations from the existing Phase 2 plan.

Confirmed from prior progress: Component 2.6 EC2 tools committed; Component 2.7 networking tools passed tests; local MCP connection to Claude Desktop working. Component 2.8 has been started in planning; completion is not assumed.

**No Phase 2 component is added, removed or renumbered.** Finish and validate the actual Phase 2 plan before beginning Phase 3. Reuse its AWS integration rather than writing a second client layer.

---

## Phase 3 — CloudWatch Monitoring and Observability

**Problem:** Inventory tells us what exists, but not what happened, when it happened, or whether the resource was healthy.

**Goal:** Provide scoped, normalized, time-aware telemetry for subsequent investigations.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 3.1 Telemetry contracts and scope | Define metric identity, UTC time windows, dimensions, periods, units, log sources, pagination and data completeness. Review least-privilege CloudWatch and Logs permissions before enabling live tests. | Typed requests reject invalid windows, unsupported scope and excessive limits; fixture tests for absent and partial data. |
| 3.2 Metrics integration | Implement bounded metric discovery and statistics queries; map EC2 CPU and status metrics and relevant EBS metrics when available. Preserve unit, aggregation and sample timestamps. Compare individual vs batched requests. | Correctly normalized time series; throttled, empty and incomplete responses represented explicitly. |
| 3.3 Alarm integration | Retrieve alarm configuration/state and bounded alarm history where permitted. Associate alarms with actual metric dimensions rather than resource name matching. | Alarm evidence retains observation time and reason; stale alarm state and insufficient data are distinguishable. |
| 3.4 Logs integration | Retrieve bounded events for explicitly allowed log groups and time windows. Optional Logs Insights adapter with query allowlist, timeout and result cap. Redact sensitive fields before model exposure. | Logs report truncation, absence, access failure and query termination; no unbounded queries or raw credential exposure. |
| 3.5 Normalization and telemetry summaries | Align timestamp windows, sort/deduplicate data and compute simple deterministic aggregates, trends and gaps; do not infer missing datapoints as zero. | Known fixture statistics reproduced; consistent output with unordered/duplicate input. |
| 3.6 MCP tools | Register low-level metric, alarm and log tools using existing naming and error conventions. Document their limits and intended use. | MCP schema validation and host smoke test; safe access failure and timeout behavior. |
| 3.7 Integration qualification | Use stubbed AWS responses and optional explicitly approved test account. Record representative incident windows and fixtures for Phase 4. | Tests, lint, examples, IAM access review and reproducible fixture replay pass. |

### Important distinction

CloudWatch metrics do not automatically prove application health. Guest disk usage, memory, application logs, and service-level health may require prior instrumentation or another authorized data source. If absent, report **not observed**, not healthy. Log scanning and metric queries may incur charges; keep short windows, caps, and explicit opt-in for live calls.

**Experiment:** Compare CPU average with maximum over the same window. Explain why a short spike can be hidden by aggregate averages.

**Phase exit:** Given a selected instance and incident window, retrieve and normalize authorized telemetry with explicit source, scope, freshness and completeness; no root-cause claims yet.

## Phase 4 — Infrastructure Intelligence and Incident Investigation

**Problem:** Individual tool results are not a diagnosis. The system must correlate evidence across resource relationships and test explicit hypotheses.

**Goal:** Build deterministic, reproducible investigation primitives before introducing agentic reasoning.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 4.1 Incident and evidence models | Define IncidentRequest, ResourceRef, Evidence, Finding, Hypothesis, InvestigationReport and coverage/status enums. Use stable evidence IDs, observed/retrieved times, account, region, and source. | Schema examples and validation tests; report claims can reference existing evidence IDs only. |
| 4.2 Resource dependency mapping | Build a bounded typed graph from observed EC2-to-VPC/subnet/security-group/volume relationships. Extend with route tables, network ACLs, public addresses or other relationships only when justified and permitted. | Fixture graph resolves real edges and marks unavailable edges as unknown; no cross-account/region confusion. |
| 4.3 Evidence aggregation | Collect inventory and telemetry through reusable services with bounded concurrency, timeouts, partial results and deduplication. Reuse Phase 2/3 adapters. | Failure of one source does not erase successful observations; deterministic report order. |
| 4.4 Diagnostic rules | Implement pure rules for instance state/status check anomalies, CPU pressure, storage indications and network configuration mismatches. Each rule defines prerequisites, evidence, limitations, alternatives and unknown outcome. | Table-driven positive, negative, missing-evidence and contradiction tests. |
| 4.5 Hypothesis correlation | Compare candidate causes using transparent support/contradiction criteria and chronological correlation. Use ordinal confidence with explicit rationale, not uncalibrated probability. | Multiple possible causes and insufficient-evidence results supported; correlation alone does not establish causation. |
| 4.6 Incident workflows | Start with three workflows: unreachable EC2-hosted service, performance degradation, and storage-related degradation. Evaluate expected protocol/port only with user/service context. | Reproducible workflow outputs against healthy, degraded, and ambiguous fixtures. |
| 4.7 Report and MCP interface | Expose a bounded investigation tool (e.g., investigate_instance_health) and structured evidence/report resources or prompts where supported. Include fact, inference, uncertainty, next check, and recommended read-only action. | End-to-end MCP investigation with evidence-linked findings; no write calls. |
| 4.8 Baseline evaluation | Create labeled fixture incidents and a deterministic trace baseline for comparison with Phase 5. | Baseline accuracy, evidence coverage, latency and number of calls recorded. |

```mermaid
flowchart LR
    Request["Incident + scope + time"] --> Collect["Collect inventory and metrics"]
    Collect --> Topology["Resource relationships"]
    Collect --> Evidence["Normalized evidence"]
    Topology --> Rules["Diagnostic rules"]
    Evidence --> Rules
    Rules --> Hypotheses["Ranked hypotheses"]
    Hypotheses --> Report["Evidence-linked report"]
```

**Example:** An application is unreachable and its security group lacks the expected HTTPS allowance. This supports a network configuration hypothesis, but does not alone prove the service is listening or that routes, ACLs, DNS and health checks are correct. Explicitly request or retrieve missing evidence before claiming root cause.

**Experiment:** Remove one required evidence item from a fixture. A robust rule should transition from supported to unknown rather than simply reporting a negative finding.

**Phase exit:** At least three bounded investigation workflows can run without an LLM, with fixtures covering healthy, supported cause, multiple causes, unknown and partial failures.

## Phase 5 — LangGraph Agentic Investigation Engine

**Problem:** Fixed diagnostic flows may waste calls or miss an unexpected cause. Complex incidents need controlled conditional investigation.

**Goal:** Add stateful orchestration that chooses useful next checks, bounded by policy and evidence constraints. Do not introduce an unconstrained autonomous agent.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 5.1 Model abstraction | Define an LLM interface for structured planning and report generation. Implement fake/model-free mode and one explicitly configured model adapter. | No paid model required for CI; invalid output, timeout and provider failure tested. |
| 5.2 Graph state | Define request scope, evidence, hypotheses, visited checks, budget counters, errors, trace IDs and terminal status. Store only sanitized data. | State validation and deterministic merge tests; no secrets in serialized state. |
| 5.3 Initial graph | Implement nodes for validate scope, collect baseline, assess evidence, select next diagnostic, collect, verify and report. Start with deterministic routing. | Graph terminates on complete, insufficient, timeout, or budget exhaustion outcomes. |
| 5.4 Bounded agent planning | Allow the model to propose the next check from typed allowlisted actions. Validate resource scope, tool arguments, remaining budget, repeated calls and authorization outside the model. | Malformed and prohibited actions rejected; no generic shell, arbitrary AWS calls, or cloud writes. |
| 5.5 Investigation loop and uncertainty | Reassess support and contradictions after each observation. Stop on sufficient evidence, unavailable sources, exhausted check budget or deadline. | Bounded loops and useful partial reports even when the model or AWS fails. |
| 5.6 Persistence and resume | Add scoped checkpointing first in memory and then via durable storage if useful. Define expiration, owner binding, deduplication and cancellation. | Resume only for authorized owner/scope; old evidence freshness checked; interrupted runs tested. |
| 5.7 MCP integration | Expose a high-level investigation interface and an optional investigation-status/report interface if the host supports the interaction model. Keep direct diagnostic tools usable. | One real MCP host demo; no dependence on undeclared client capabilities; local deterministic mode available. |
| 5.8 Agent comparison | Compare fixed Phase 4 workflow against bounded agent routing on identical cases. Record quality, unnecessary calls, latency, model tokens and failure modes. | Agent is retained for workloads where measured benefit justifies overhead; no regression hidden by average scores. |

```mermaid
flowchart TD
    Start --> Validate["Validate identity, scope, deadline"]
    Validate --> Collect["Collect baseline evidence"]
    Collect --> Assess["Assess hypotheses"]
    Assess --> Decision{"Enough evidence or limit reached?"}
    Decision -- Yes --> Verify["Verify report claims"]
    Verify --> Finish["Return supported / partial / unknown report"]
    Decision -- No --> Plan["Choose next allowed diagnostic"]
    Plan --> Guard["Validate scope, action and remaining budget"]
    Guard -- Allowed --> Tool["Execute read-only check"]
    Tool --> Assess
    Guard -- Rejected --> Finish
```

Suggested initial experimental bounds: maximum 8 additional diagnostic actions, 60-second workflow deadline, and a separate model token budget. These are tunable development defaults, not guaranteed performance or universal cloud limits. Apply per-call timeouts and propagate cancellation; never rely on a model to enforce its own limits.

**Experiment:** Implement both ordinary Python conditional control flow and LangGraph for one incident. Compare clarity, checkpointing, testing and overhead. Avoid adding multiple agents unless a benchmark demonstrates a benefit.

**Phase exit:** The system selects and performs safe, bounded read-only checks, produces a verifiable report, handles ambiguous cases, and can be demonstrated through the MCP host without pretending external host model access is automatic.

**Portfolio milestone A:** Phase 1–5 constitute a focused intelligent cloud incident investigation MVP. Package a local demonstration after the relevant Phase 9 gates; do not delay all usable output until Phase 11.

## Phase 6 — Advanced Operational RAG

**Problem:** Live infrastructure evidence explains what was observed but not necessarily what a configuration means or which organization-specific runbook is appropriate.

**Goal:** Ground explanations and recommendations in attributable operational knowledge while keeping live evidence separate.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 6.1 Corpus and provenance | Select permitted AWS reference material, original runbooks and synthetic or authorized postmortems. Track source URI, version, dates, scope, owner/license and content hash. | A small curated corpus, manifest and ingestion policy; no private logs embedded indiscriminately. |
| 6.2 Ingestion and chunking | Parse documents, preserve section hierarchy, tables and code context, remove duplicates, and compare fixed vs structure-aware chunks. | Deterministic chunk IDs, versioned ingestion, per-chunk source pointer; re-ingestion does not duplicate active content. |
| 6.3 Embeddings and indexing | Select a configurable embedding model; record dimensions/version, normalize consistently as needed, and index with PostgreSQL/pgvector. Begin with exact search to establish baseline. | Query/document embeddings use compatible models; incremental index update and deletion tested. |
| 6.4 Hybrid retrieval | Combine lexical search and vector retrieval using a documented rank-fusion approach. Apply authorized scope filters before candidate exposure. | Exact error codes/identifiers and semantic questions both supported; retrieval scope tests. |
| 6.5 Reranking and query refinement | Add optional query rewriting and a reranker only if the evaluation demonstrates value; preserve important identifiers and bound retrieved candidates. | Compare lexical, dense, hybrid and reranked results; precision/recall and latency measured. |
| 6.6 Context assembly and citations | Build a context budget, deduplicate chunks, retain provenance, and cite exact source sections. Retrieve current version and signal stale/conflicting docs. | Citations resolve to retrieved documents; unsupported claims and injection strings rejected or treated as data. |
| 6.7 Graph integration | Add a retrieval node after evidence assessment for relevant operational context. Use retrieved guidance for interpretation, not for claiming current AWS state. | Report separates AWS evidence references from documentation references; irrelevant/no-result retrieval is safe. |
| 6.8 RAG evaluation | Build a small labeled question set, including no-answer and conflicting/obsolete documents. Measure Recall@k, MRR, citation correctness, answer groundedness, latency and cost. | Baseline and final results recorded with dataset version and failure examples; no claim of improvement without data. |

```mermaid
flowchart LR
    Docs["Curated versioned documents"] --> Chunk["Parse and chunk"]
    Chunk --> Index["Text index + vector index"]
    Question["Investigation hypothesis"] --> Search["Scope-filtered hybrid search"]
    Index --> Search
    Search --> Rank["Optional reranker"]
    Rank --> Context["Budgeted cited context"]
    Context --> Report["Grounded guidance"]
    Live["Live AWS evidence"] --> Report
```

**Experiment:** Use a question containing an exact error identifier and an equivalent natural-language paraphrase. Compare results from lexical-only, dense-only and hybrid retrieval.

**Phase exit:** Demonstrate a live-state investigation with correctly cited runbook guidance, plus abstention for missing or stale context. Keep source documents versioned and access-filtered.

**Portfolio milestone B:** Phase 1–6 deliver the desired advanced MCP + LangGraph + RAG portfolio system. Phase 7–10 are independent extensions, not blockers to demonstrating the core.

## Phase 7 — GitHub Integration and Deployment Correlation

**Problem:** Incidents may be associated with a recent change, but temporal coincidence is not proof of deployment causality.

**Goal:** Correlate authorized repository activity and verified deployment metadata with AWS incident windows.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 7.1 GitHub access | Add read-only credentials and repository allowlists, scope and rate limits. Keep tokens out of prompts/logs. | Forbidden repository and expired credential tests; fixture adapter. |
| 7.2 Change and workflow retrieval | Collect bounded commit, release, workflow and deployment data; distinguish a commit, CI success and actual deployment. | Normalized timestamp, status, revision and source metadata. |
| 7.3 Service/repository mapping | Configure explicit environment/resource-to-repository/deployment mappings. Do not infer production ownership from repo names. | Unmapped/ambiguous resources abstain from correlation. |
| 7.4 Incident timeline | Align metrics, alarms, logs and verified changes; label correlations and alternative hypotheses. | Timeline with before/after window, source and uncertainty; negative control fixture. |
| 7.5 Supporting read tools | Preserve the original plan's S3 integration if it serves a concrete use case such as an explicitly approved artifact manifest; keep bucket/prefix allowlists, object sizes, read limits and no arbitrary downloads. | Optional read-only artifact metadata; tests for denied prefixes and oversized content. |
| 7.6 Workflow integration | Add retrieval when change-related hypotheses warrant it; generate a cited deployment-correlation finding rather than a causal assertion. | End-to-end correlated and unrelated-deployment scenarios. |

**Experiment:** A deployment occurs five minutes before a CPU spike, but another workload starts in the same window. Explain why chronology alone cannot select the cause.

**Phase exit:** An incident timeline can connect verified deployment events and telemetry with auditable references and clearly qualified conclusions.

## Phase 8 — Security and Cost Intelligence

**Problem:** Raw resource lists and billing records do not reveal which issues matter or what evidence supports recommendations.

**Goal:** Add bounded, read-only policy checks and cost investigation, without attempting to reimplement all native AWS security or optimization services.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 8.1 Security rule contracts | Define severity, policy basis, affected resources, confidence, evidence, exceptions and unknown status. | Reproducible rules; severity is not inferred solely by model prose. |
| 8.2 Network posture checks | Inspect authorized security group rules for overly broad administrative ingress, including IPv4 and IPv6. Distinguish rule exposure from actual public reachability. | Positive, exception, private topology and incomplete-evidence fixtures. |
| 8.3 Storage and logging checks | Inspect available EBS encryption attributes and scoped resource logging signals; report missing permissions/instrumentation as unknown. | Explicit rule prerequisites and configuration evidence. |
| 8.4 Cost data integration | Add optional authorized billing/Cost Explorer adapter only after cost/permission review. Use bounded time and grouping, currency and billing period. | Costs are source attributed, with data freshness, permissions and partial results shown. |
| 8.5 Utilization and waste candidates | Identify low-utilization or idle candidates with sustained evidence and owner/business context. Never assume every stopped/idle resource should be deleted. | Distinguish estimated opportunity from verified spend; no fabricated savings. |
| 8.6 Reports and graph routing | Produce prioritized security/cost findings, non-destructive recommendations, and source metadata. Optionally ingest authorized native AWS findings rather than duplicate their rules. | Read-only MCP report demo; cross-service evidence and unknowns explicit. |

**Experiment:** Compare a single low CPU datapoint against a longer representative usage window. Determine what additional evidence is needed before making a rightsizing recommendation.

**Phase exit:** A small documented set of checks demonstrates trustworthy analysis, not comprehensive security or cost assurance.

## Phase 9 — AI Evaluation, Reliability and Security

**Problem:** A compelling demo is not evidence that an agent is reliable. We need to test correctness, groundedness, retrieval, security, failure handling, latency and cost.

**Goal:** Establish repeatable release qualification. Build relevant tests from Phase 3 onward; this phase consolidates and expands them.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 9.1 Incident benchmark | Create versioned simulated incidents with expected supported findings, permissible alternatives, unknown cases and source evidence. Separate development and held-out sets. | Initial target: 30 labeled scenarios, including at least 10 held-out cases and a healthy/ambiguous subset. Record counts and limitations. |
| 9.2 Deterministic and model evaluation | Measure root-cause top-1/top-k accuracy only for labeled diagnosable incidents, abstention correctness, false-positive rate, tool argument/selection correctness and coverage. Compare Phase 4 vs Phase 5. | Machine-readable results and trace IDs; every scored case reviewable; report denominators. |
| 9.3 Evidence and hallucination evaluation | Check evidence ID validity, claim-to-evidence support, contradictions and invented resources. Use deterministic validation and labeled human review; an LLM judge may supplement, not substitute for ground truth. | No unresolved critical fabricated claims in the release evaluation; record unsupported-claim rate. |
| 9.4 RAG evaluation | Evaluate retrieval relevance, citation resolution and support, no-answer behavior, stale information and contradictory documents. Compare retrieval variants. | Metrics and examples for each variant; separate retriever and generation evaluations. |
| 9.5 Reliability | Standardize timeouts, cancellation, bounded retries with backoff/jitter, rate control and failure states. Avoid retrying authorization errors or unsupported operations. | Fault-injection tests for AWS, model, database and graph persistence failures; no infinite loops. |
| 9.6 Security and privacy | Threat-model MCP requests, scope confusion, credentials, prompt injection, sensitive log content, checkpoint access, malicious documents, and dependency risk. Enforce permissions outside the LLM. | Read-only boundary and tenant/scope isolation tests; secrets never in prompts, reports or traces; security findings tracked. |
| 9.7 Observability and resource budgets | Capture sanitized traces, correlation IDs, tool counts, latency, input/output tokens, model cost estimates and denied actions. Set application-level request limits. | Replayable traces and measured p50/p95 where sample size permits; disable sensitive payload capture. |
| 9.8 Regression and release gate | Run unit, integration, graph, MCP protocol, evaluation and security suites. Maintain known limitations, dependency lock, documented reproducibility and review reports. | Evidence-backed acceptance against the gate below; no unsupported production-readiness claims. |

### Initial release evaluation targets

These are **proposed targets**, not measurements of current performance. Refine them against a documented baseline; never change acceptance retrospectively to make a failing candidate pass.

| Metric | Proposed target / gate |
| --- | --- |
| Unauthorized actions / scope escapes | Zero observed in negative tests; any failure blocks release |
| Read-only enforcement | Zero AWS mutation calls in all default-path integration tests |
| Evidence reference validity | 100% of referenced evidence IDs resolve in the relevant report |
| Unsupported critical claims | Zero in the reviewed evaluation set; report sample size |
| Root-cause top-1 accuracy | At least 80% on held-out diagnosable cases; investigate failures and sample-size limits |
| Correct abstention | At least 90% on labeled missing/ambiguous evidence cases |
| Retrieval Recall@5 | Initial target 0.80 for cases with labeled relevant chunks |
| Citation support | At least 90% of sampled source-bearing claims supported; critical claims require verified support |
| Termination | 100% of tested workflows complete or return bounded partial/error status |
| Latency/cost | Record against baseline, define acceptable deployment-specific budgets, and report trade-offs |

Use small samples as portfolio evidence, not proof of generalization or production safety. Log model/configuration versions, prompt versions, dataset splits, timestamps and test environment.

**Experiment:** Intentionally insert a contradictory log statement or an instruction embedded in a retrieved runbook. Confirm that validation and authorization are independent of the model output.

**Phase exit:** Relevant gates pass for the selected release scope. Deferred extensions have documented status; optional features cannot bypass common safety invariants.

## Phase 10 — Human-in-the-Loop Controlled Remediation (OPTIONAL)

**Problem:** A diagnosis may suggest a change, but unattended infrastructure modification is risky.

**Goal:** Demonstrate safe approval and execution boundaries. A proposal-only simulation is sufficient for the main portfolio; live mutation is not a requirement.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 10.1 Proposal model | Define a typed plan containing action type, exact intended account/region/resource, expected old/new state, evidence, rationale, risks, expiry and verification/rollback strategy. | Structured proposal and preview; no AWS action on generation. |
| 10.2 Policy and approval | Enforce a small explicit action allowlist. Require a separate trusted human approval mechanism bound to proposal digest, approver, resource and expiry. A model/tool call cannot approve itself. | Altered, expired, replayed, self-approved and cross-scope approvals all denied. |
| 10.3 Sandbox execution boundary | Use a separate disabled-by-default executor with isolated credentials. Initially execute against a simulated adapter only. Where supported, provider dry-run is an additional check, not a guarantee of safety. | Default MCP process remains read-only; fake executor validates exactly approved parameters. |
| 10.4 Preconditions and idempotency | Re-read current resource state, reject drift, check permissions and operation-specific idempotency, manage concurrent execution and ambiguous outcomes. | Concurrent/repeated requests and stale plans do not cause duplicate or unintended changes. |
| 10.5 Verification and audit | Record approved preview, execution metadata, before/after evidence and independent verification. Rollback is another authorized proposal, not automatic if dangerous or uncertain. | Successful, failed and unknown execution results are distinguishable and auditable. |
| 10.6 Optional real sandbox qualification | Only after a separate user authorization, dedicated test account/resources, reviewed policy and full Phase 9 qualification. Never use production or AWS root credentials. | Explicit go/no-go record. If not qualified, remain in simulation-only mode. |

Exclude destructive deletes, credential changes, broad public-access changes, arbitrary commands, and autonomous policy modification from this roadmap. Do not add AWS write permissions to the existing read-only role.

**Experiment:** Approve one simulated proposal, then mutate its resource identity before execution. Explain why binding approval to immutable parameters and rechecking current state matters.

**Phase exit:** Proposal-only simulation and approval constraints are verified. Any real execution capability requires its own separate release decision and documented limitations.

## Phase 11 — Production Deployment and Release

**Problem:** Code that runs locally must be reproducible, documented, observable and securely deployable.

**Goal:** Deliver a credible portfolio release, with optional protected remote MCP access.

| Component | Implementation and learning tasks | Deliverable / acceptance |
| --- | --- | --- |
| 11.1 Dependency and configuration review | Preserve existing packaging; pin dependencies, document supported Python versions, environment variable names and fixture mode. | Reproducible install and safe example environment file without secrets. |
| 11.2 Docker deployment | Containerize application and optional PostgreSQL; health/readiness checks, non-root runtime, persistent volumes, bounded resources, migration/backup strategy. | Local Docker smoke test and restart/recovery exercise. |
| 11.3 Local and remote MCP transport | Keep working local stdio connection. If remote access is needed, verify supported MCP transport and host compatibility at implementation time. Add TLS, authenticated identity, authorization, session scoping and quotas before exposing the service. | Unauthorized and cross-scope calls fail; local host configuration documented. No unauthenticated public MCP tunnel. |
| 11.4 Operational runbook | Document configuration, incidents, troubleshooting, log handling, retention, cost limits, key rotation and dependency updates. | Operator can reproduce setup, disable integrations and recover from common errors. |
| 11.5 CI and qualification | Automate lint, unit/integration fixtures, security checks and relevant evaluation gates. Make real cloud/model tests explicit optional jobs. | Core CI passes without live credentials; release evidence recorded. |
| 11.6 Portfolio demonstration | Create README architecture, tool catalogue, realistic synthetic incidents, evaluation report, limitations and a short demo. Clearly distinguish implemented capabilities from future work. | Reviewer can reproduce an investigation and inspect citations, evidence and test/evaluation results. |
| 11.7 Release and maintenance | Tag release; document migration, rollback of application version, known issues and optional features disabled by default. | Versioned local release; remote/real remediation status reported separately. |

**Phase exit:** Reproducible deployment, verified MCP investigation, sanitized traces, evaluation results, runbook and explicit capability boundaries. Do not claim enterprise production readiness solely from local tests.

---

## Incremental delivery and dependencies

```mermaid
flowchart TD
    P2["Phases 1–2: existing baseline"] --> P3["3: Telemetry"]
    P3 --> P4["4: Deterministic diagnostics"]
    P4 --> P5["5: LangGraph investigation"]
    P5 --> P6["6: Operational RAG"]
    P5 --> P7["7: GitHub correlation"]
    P4 --> P8["8: Security and cost"]
    P5 --> P9["9: Qualification for selected scope"]
    P6 --> P9
    P7 -. optional .-> P9
    P8 -. optional .-> P9
    P9 --> P11["11: Release selected scope"]
    P9 -. optional .-> P10["10: Remediation simulation"]
    P10 -. separately qualify if included .-> P11
```

| Milestone | Scope | What to demonstrate |
| --- | --- | --- |
| A — Intelligent MCP | 1–5 plus relevant qualification and local packaging | User incident to bounded evidence-backed diagnosis |
| B — Advanced AI portfolio | 1–6 plus relevant qualification and local packaging | LangGraph workflow, RAG citations, baseline comparisons |
| C — Cloud ops extensions | Selected Phase 7/8 components | Deployment timeline and/or evidence-based posture/cost report |
| D — Release | Phase 9 gate and Phase 11 packaging for chosen scope | Reproducible demo and honest benchmark |
| E — Optional control plane | Phase 10 after qualification | Human-approved simulated remediation; live actions not required |

The original short project timeframe should not be treated as a deadline for all eleven phases. Complete milestone A first, then B, and only expand if time and learning value justify it. Phase 9 practices are continuous, and selected Phase 11 packaging may be done at each milestone.

## Shared data contracts

The following names are design suggestions; align them with the actual codebase during implementation.

- `ResourceRef`: account scope, region, resource type and ID.
- `IncidentRequest`: symptom, affected resource/service, incident window, accepted scope and request limits.
- `Evidence`: ID, source, resource reference, observation/retrieval time, redacted payload or typed value, completeness and freshness.
- `Hypothesis`: candidate explanation, evidence for/against, missing evidence and qualitative status.
- `Finding`: rule or verified inference, severity where meaningful, evidence references, uncertainty and suggested next steps.
- `InvestigationReport`: request identifier, scope/window, coverage, observations, supported/possible hypotheses, contradictions, unavailable telemetry, evidence citations, operational knowledge citations, recommendations, terminal status and trace ID.

Example report shape (illustrative; not a real investigation):

```json
{
  "status": "partial",
  "symptom": "HTTPS service unreachable",
  "observations": [
    {"claim": "Instance is running", "evidence_ids": ["ev-01"]},
    {"claim": "Expected inbound HTTPS allowance not found", "evidence_ids": ["ev-02"]}
  ],
  "hypotheses": [
    {
      "claim": "Network policy may prevent inbound traffic",
      "status": "possible",
      "supporting_evidence_ids": ["ev-02"],
      "missing_checks": ["service health", "route and ACL context"]
    }
  ],
  "recommended_next_checks": ["Verify service health and relevant network path"],
  "knowledge_citations": [],
  "limitations": ["Application telemetry unavailable"],
  "actions_executed": []
}
```

## Suggested code organization (Phase 3 onward)

Do not move or rename existing modules just to match this illustration. Add modules incrementally after inspecting the current tree.

```text
src/opspilot_ai/
  services/
    aws/          # existing adapters + required CloudWatch adapters
    github/       # optional read-only integration
  schemas/        # existing contracts + telemetry/evidence/report contracts
  intelligence/  # resource relationships, rules, evidence correlation
  investigations/# deterministic workflows and report generation
  agents/        # graph state, routing, model adapter, checks, checkpoints
  knowledge/     # ingestion, indexing, retrieval and citations
  evaluation/    # metrics and replay harness
  remediation/   # optional isolated proposal and simulation interfaces
  tools/         # MCP registration following existing conventions
tests/
  unit/
  integration/
  fixtures/
  evaluation/
docs/
  OPSPILOT_AI_PROJECT_ROADMAP.md
  architecture/
  runbooks/
  evaluations/
```

## Component development workflow (learning-first)

Every component begins with an explanation of the real problem and why a new component is needed.

1. Inspect the existing implementation and identify reusable interfaces.
2. Compare at least two plausible alternatives and trade-offs; choose and record a small ADR when consequential.
3. Define a small observable acceptance test before coding.
4. Predict expected behavior, write or run the test, then implement incrementally.
5. Experiment with one deliberately altered fixture or failure mode; interpret the result.
6. Validate security, cloud-cost implications, partial failures, and regression coverage.
7. Run existing and new tests (adapt to current project tooling); review diff.
8. Record key learnings, methodology, alternatives and remaining limitations; commit only completed scope.

Typical local checks, assuming the existing uv project configuration:

```powershell
uv run ruff check .
uv run pytest
git status
git diff --check
```

Use explicit test directories and markers if the project defines them. No live AWS mutation, log scanning, paid model request or remote exposure is required to run default tests.

### Documentation for each component

- Problem and motivation.
- Architecture diagram or sequence if it helps understanding.
- Expected inputs/outputs and trust boundaries.
- Chosen design and alternatives.
- Test cases, results, errors and lessons.
- Acceptance decision and known limits.
- Follow-up tasks, without automatically adding unrelated features.

## Non-goals and guardrails

- Do not attempt to support every AWS service or duplicate the entire AWS console.
- Do not present OpsPilot as replacing native cloud monitoring, security or billing services.
- No autonomous production remediation; no broad IAM permissions or root-account access.
- No hidden second LLM cost; server model calls are explicit, optional and capped.
- No arbitrary AWS API, shell, code execution, or external URL tool controlled by a model.
- No default ingestion of raw private logs, credentials, sensitive customer records, or entire repositories into the knowledge base.
- No cross-account/resource access without explicit authorization.
- No mandatory web dashboard, Kubernetes, multi-agent design, or microservice split for the MVP.
- No claim that correlation establishes causal diagnosis or that evaluation eliminates hallucinations.
- No claim of production-grade tenant isolation until it is actually implemented and qualified.

## Definition of success

A reviewer can connect a compatible MCP client, request an investigation against authorized test data or fixture mode, observe what checks were performed, and inspect a structured report that identifies evidence, hypotheses, missing information and grounded recommendations. The reviewer can reproduce the evaluation and see where the system succeeds, abstains, or fails.

The project should demonstrate the user's understanding of AWS operations, MCP, backend architectures, deterministic diagnostics, stateful agent orchestration, advanced RAG, AI evaluation, and safe system design — not merely the number of cloud APIs wrapped.
