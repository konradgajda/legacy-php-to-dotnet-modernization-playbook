# Legacy System Modernization Playbook

A technology-agnostic method for replacing legacy business capabilities with minimum unacceptable risk through inventory, executable architecture, evidence, incremental integration, controlled transition, and continuous learning.

This repository uses legacy PHP to ASP.NET Core and Blazor as concrete reference profiles. Its first executable implementation pack covers PHP Web API to ASP.NET Core migration. Replaceable technology guidance and implementation packs demonstrate the method; they do not define it.

## How to Use the Playbook

Start with the [Technology-Agnostic Modernization Core](docs/00-technology-agnostic-core.md). Keep its risk, evidence, traceability, verification, transition, recovery, and learning rules for any source and target technology.

Then select or create:

- Validated **migration and general Factory job requests** for owner intent, private workspaces, materials, profiles or packs, data policy, autonomy, model preference, budgets, gates, stop conditions, and outputs.
- A **source profile** for technology-specific discovery and behavior capture.
- A **target profile** for application architecture, dependencies, implementation conventions, and validators.
- An optional **platform profile** for approved artifact delivery, configuration, deployment, promotion, rollback, and evidence.
- An **implementation pack** when a supported source, target, and workload pairing provides executable scripts, templates, harnesses, and agent workflows.
- Migration slices that are independently reversible delivery units but integrated increments of one target system.

The PHP, ASP.NET Core, EF Core, Blazor, LINQPad, and golden .NET materials in this repository form the first source/target profile pair.

Before writing target code for a slice, establish a reviewed test strategy against the legacy baseline and prove that its harness detects a controlled wrong result. Preserve the specification, sanitized fixtures, baseline, implementation increments, and test results as reviewable Git states. Accepted slice tests become regression protection for later integration and refactoring.

## Playbook Phases

| # | Phase | Description |
|---|-------|-------------|
| 0 | [Technology-Agnostic Core](docs/00-technology-agnostic-core.md) | Stable kernel, replaceable profiles, integrated slices, evidence, learning, and optimization cadence |
| 1 | [Assessment & Inventory](docs/01-assessment-and-inventory.md) | Catalog apps, endpoints, dependencies, and risk |
| 2 | [Architecture Strategy](docs/02-architecture-strategy.md) | Strangler Fig pattern, YARP routing, database strategy |
| 2A | [Authentication & Authorization](docs/02a-authentication-and-authorization.md) | Identity trust, claims, permissions, rotation, logout, and parity |
| 2B | [Data & Schema Coexistence](docs/02b-data-and-schema-coexistence.md) | Shared writes, concurrency, schema evolution, database objects, and caches |
| 2C | [Routing & Observability](docs/02c-routing-and-observability.md) | Production routing, health, failback, correlation, and telemetry |
| 3 | [Web API Migration](docs/03-web-api-migration.md) | Endpoint-by-endpoint migration with shadow/canary modes |
| 3A | [Layer-by-Layer Migration](docs/03a-layer-by-layer-migration.md) | Controllers → DAL (EF Core) → Business layer rebuild |
| 3B | [Non-HTTP Workloads](docs/03b-non-http-workloads.md) | Jobs, queues, files, webhooks, ownership transfer, and reconciliation |
| 4 | [Blazor Frontend Migration](docs/04-blazor-frontend-migration.md) | Page-by-page frontend migration to Blazor |
| 5 | [Testing & Validation](docs/05-testing-and-validation.md) | Pre-implementation testability, contract tests, response comparison, and regression gates |
| 5A | [LINQPad Validation Testing](docs/05a-linqpad-validation-testing.md) | Mass GET comparison, write scenarios, Docker DB, automation |
| 5B | [Canonical Response Comparison](docs/05b-canonical-response-comparison.md) | Normalization, approved differences, mismatch metrics, and evidence |
| 6 | [Cutover & Rollback](docs/06-cutover-and-rollback.md) | Staged rollout, instant rollback, monitoring |
| 6A | [Incident & Data Recovery](docs/06a-incident-and-data-recovery.md) | Containment, affected-write scoping, correction, and verification |
| 7 | [AI-Assisted Analysis](docs/07-ai-assisted-analysis.md) | Using AI for code translation and test generation |
| 7A | [Copilot Multi-Model Workflow](docs/07a-copilot-multi-model-workflow.md) | Technology-agnostic agents for features, fixes, refactoring and migrations; model selection and quality gates |
| 8 | [Lessons Learned](docs/08-lessons-learned.md) | Reusable engineering lessons without customer-specific details |
| 9 | [Migration Factory](docs/09-migration-factory.md) | Executable architecture contracts, automation boundaries, gates, and metrics |
| 10 | [Publication Safety](docs/10-publication-safety.md) | Data ownership and public-release review controls |

## Reusable Templates

- [Migration Request Context Form](factory/templates/migration-request-context.md)
- [General Factory Job Request Form](factory/templates/factory-job-request.md)
- [Synthetic Website Job](factory/templates/factory-job-request.website.example.yaml)
- [Application Migration Inventory](templates/application-inventory.md)
- [Endpoint Migration Specification](templates/endpoint-specification.md)
- [Non-HTTP Workload Specification](templates/workload-specification.md)
- [Migration Slice Checklist](templates/migration-slice-checklist.md)
- [Migration Traceability Matrix](templates/migration-traceability-matrix.md)
- [Migration Learning Record](templates/migration-learning-record.md)
- [Copilot Multi-Model Agent Bundle](templates/copilot-multi-model/README.md)

Templates are intentionally empty and organization-neutral. Completed customer
inventories, source captures, designs, and generated deliverables must remain in
repositories owned by the relevant organization.

## Factory And Implementation Packs

- [Migration Factory Profile Contract](factory/README.md)
- [Migration Request Context Schema](factory/schemas/migration-request-context.schema.json)
- [Factory Job Request Schema](factory/schemas/factory-job-request.schema.json)
- [Model Catalog Schema](factory/schemas/model-catalog.schema.json)
- [Knowledge Source Schema](factory/schemas/knowledge-source.schema.json)
- [Knowledge Chunk Schema](factory/schemas/knowledge-chunk.schema.json)
- [Knowledge Citation Schema](factory/schemas/knowledge-citation.schema.json)
- [Knowledge Repository Reference Schema](factory/schemas/knowledge-repository-reference.schema.json)
- [Knowledge Indexing v1 Implementation Pack](factory/implementation-packs/knowledge-indexing-v1/README.md)
- [ASP.NET Migration v1 Target Profile](factory/profiles/aspnet-migration-v1/target-profile.yaml)
- [Kubernetes and Helm Platform Profile v1](factory/platform-profiles/kubernetes-helm-v1/README.md)
- [Hybrid WSL Factory Runtime v1](factory/runtime-profiles/hybrid-wsl-v1/README.md)
- [Dependency Rules](factory/profiles/aspnet-migration-v1/dependency-rules.md)
- [Compatibility Rules](factory/rules/compatibility-rules.yaml)
- [Golden .NET Migration Slice](factory/templates/dotnet-migration-solution/README.md)
- [PHP Web API to ASP.NET Core Implementation Pack](factory/implementation-packs/php-webapi-to-aspnet-core/README.md)
- [Implementation Pack Assessment](factory/implementation-packs/php-webapi-to-aspnet-core/docs/implementation-assessment.md)
- [Repository Agent Guidance](AGENTS.md)

Run `python3 scripts/validate_playbook.py` to validate YAML, required factory assets, and local documentation links. CI also builds the golden solution and executes its architecture checks on .NET 8.

The playbook defines required delivery evidence without prescribing one organization's platform.
Pipeline, infrastructure, hosting, and service-management integration may be supplied by platform
teams and may differ between Azure Web Apps, Kubernetes, or another approved runtime. A migration
slice records those dependencies, owners, request references, and acceptance evidence; the current
implementation focus remains the migrated solution and its locally executable quality controls.

## Migration Flow Overview

```mermaid
flowchart LR
    A[Assessment] --> B[Target architecture profile]
    B --> T[Prove test strategy against legacy baseline]
    T --> C[Capability migration]
    C --> D[Verification]
    D --> E[Controlled transition]
    E --> F[Integration and observation]
    F --> G[Lessons and factory improvements]
    G --> C

```

## Strangler Fig Pattern (Core Strategy)

```mermaid
graph TB
    Client[Client] --> Gateway[Routing control plane]

    Gateway -->|Migrated capabilities| Target[Target System]
    Gateway -->|Not yet migrated| Legacy[Legacy System]

    Target --> Data[(Coexisting Data Boundary)]
    Legacy --> Data

    subgraph Migration Progress
        direction LR
        S1[Shadow Mode] --> S2["Canary 10%"]
        S2 --> S3["Canary 50%"]
        S3 --> S4[Full Cutover]
        S4 --> S5[Legacy Capability Retired]
    end

```

## Key Principles

- **Technology-agnostic kernel** — keep strategy stable while source and target profiles change
- **Strangler Fig Pattern** — coexist and replace bounded capabilities incrementally
- **Reversible by evidence** — preserve rollback until approved evidence permits retirement
- **Integrated slices** — deliver independently but reuse and extend the existing target solution
- **Evidence before confidence** — use contract, differential, operational, and recovery evidence for decisions
- **Lessons become controls** — convert mistakes into versioned tests, profiles, templates, generators, validators, or runbooks
- **Architecture is executable** — version target profiles, generate deterministic structure, and enforce boundaries in the build
- **Optimization has a cadence** — preserve correctness first, then consolidate and optimize measured issues every wave

## Sources & References

- [Martin Fowler: Strangler Fig Application](https://martinfowler.com/bliki/StranglerFigApplication.html)
- [Microsoft: Strangler Fig Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)
- [YARP (Yet Another Reverse Proxy)](https://microsoft.github.io/reverse-proxy/)
- [ASP.NET Core Documentation](https://learn.microsoft.com/en-us/aspnet/core/)
- [Blazor Documentation](https://learn.microsoft.com/en-us/aspnet/core/blazor/)
