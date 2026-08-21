# Building a Migration Factory

A migration factory is a repeatable, technology-agnostic operating model for modernizing applications and business capabilities. It combines a stable migration kernel, replaceable source and target profiles, a standard artifact model, reusable automation, quality gates, and an improvement loop. It is not a code generator that replaces engineering judgment.

## Objectives

A migration factory should:

- Reduce discovery and setup cost for each new application.
- Make scope, risk, and progress measurable.
- Produce consistent target architecture and tests.
- Preserve traceability from legacy behavior to deployed replacement.
- Automate deterministic work while escalating ambiguous behavior to people.
- Integrate every slice into the evolving target system without creating migration islands.
- Convert evidence and rework into earlier, durable controls.
- Improve after every migration wave.

## Factory Pipeline

```mermaid
flowchart LR
    Intake[Intake] --> Discover[Discover]
    Discover --> Model[Model and Enrich]
    Model --> Plan[Fit-Gap and Plan]
  Plan --> TestDesign[Design and Prove Tests]
  TestDesign --> Build[Generate and Implement]
    Build --> Verify[Verify]
    Verify --> Transition[Transition]
    Transition --> Learn[Learn and Improve]
    Learn --> Intake
```

| Stage | Inputs | Outputs | Exit gate |
| --- | --- | --- | --- |
| Intake | Candidate application, ownership, business priority | Charter, data classification, access approval | Owner and scope confirmed |
| Discover | Source, routes, database, traffic, deployment | Application inventory, dependency graph, endpoint catalog | Inventory reviewed |
| Model and Enrich | Raw inventory and runtime evidence | Intermediate migration model with stable IDs and semantics | Unknowns classified |
| Fit-Gap and Plan | Target profile and enriched model | Slice backlog, effort/risk score, rollout strategy | Plan approved |
| Design and Prove Tests | Approved slice specification and risk model | Reusable harness, sanitized fixtures, legacy baseline, negative harness check, test commands | Test strategy reviewed and able to detect a known-bad result |
| Generate and Implement | Approved slice specification and reviewed test assets | Scaffolded and handwritten target code in reviewable Git increments | Build, tests, diff, and review pass |
| Verify | Old/new systems and sanitized corpus | Unit, integration, contract, differential, and operational evidence | Zero unexplained mismatches |
| Transition | Deployment and routing controls | Shadow, canary, cutover, rollback evidence | Soak criteria met |
| Learn and Improve | Metrics, defects, review notes | Updated rules, templates, automation, and lessons | Factory assets versioned |

## Technology-Agnostic Factory Design

Keep the factory in four versioned layers:

| Layer | Contains | Changes when |
| --- | --- | --- |
| Migration kernel | Risk classification, stable IDs, evidence, fit-gap, gates, rollout, recovery, governance, and learning | The organization improves its modernization method |
| Source profile | Discovery extractors, behavior probes, source semantics, and source-specific risk rules | A source language, framework, platform, or product changes |
| Target profile | Architecture, golden solution, dependencies, deployment, implementation conventions, and validators | A target stack or approved architecture changes |
| Implementation pack | Executable workflow, schemas, templates, harnesses, generators, and specialized validators for one workload pairing | The source/target combination or workload contract changes |

Migration slices select one kernel version, source-profile version, target-profile version, and,
when used, implementation-pack version. This makes lessons attributable and allows another
technology pair or workload to reuse the method without inheriting PHP HTTP API or ASP.NET Core assumptions.

See [Technology-Agnostic Modernization Core](00-technology-agnostic-core.md).

## Intermediate Migration Model

The factory becomes scalable when discovery output is machine-readable. A minimal model should represent:

- Application and component identifiers.
- Interface method, route or trigger, auth, inputs, outputs, and consumers.
- Source modules, use cases, data access, queries, jobs, queues, files, screens, and data relationships.
- External integrations and side effects.
- Error cases and compatibility quirks.
- Data classifications and prohibited publication fields.
- Fit-gap classification.
- Target artifact links.
- Verification and rollout status.

Use stable migration IDs such as `orders-017`. IDs should survive renames and appear in specifications, generated code metadata, tests, pull requests, dashboards, and cutover records.

## Target Profiles

A target profile defines approved choices so each migration does not redesign the platform:

- Runtime and supported framework versions.
- Project boundaries and dependency rules.
- HTTP and serialization conventions.
- Non-HTTP interface and workload conventions.
- Data-access strategy.
- Authentication and authorization integration.
- Logging, metrics, traces, and health checks.
- Test frameworks and coverage policy.
- Container, deployment, configuration, and secret requirements when selected, or the interface
  and evidence expected from an externally owned platform profile.
- Required security and compliance controls.

Version target profiles. Existing migrations should record which version produced their artifacts.
Do not force one organization's Azure, Kubernetes, pipeline, or service-management choices into a
technology target profile. Keep platform realization selectable and record its owner and evidence.

## Make Architecture an Executable Contract

Do not ask an AI agent to redesign the target architecture for every slice. Define the architecture once, version it, generate its deterministic parts, and make violations fail validation. A slice specification should describe legacy behavior and migration-specific decisions, not repeat standard target responsibilities.

The executable contract consists of five reusable assets:

| Asset | Purpose |
| --- | --- |
| Versioned target profile | Defines approved projects, responsibilities, dependencies, packages, and conventions |
| Golden solution template | Creates the same project structure, references, dependency-injection wiring, and representative slice |
| Agent instructions | Tell AI tools how to work inside the approved architecture and when to stop for a fit-gap decision |
| Architecture validators | Reject forbidden references, misplaced responsibilities, and undeclared dependencies |
| Slice specification | Supplies only the behavior, compatibility requirements, evidence, and acceptance criteria for one migration slice |

```mermaid
flowchart TD
  P[Versioned target profile] --> T[Golden solution template]
  P --> I[Agent instructions]
  P --> V[Architecture validators]
  T --> A[Endpoint implementation]
  I --> A
  S[Endpoint specification] --> A
  A --> V
```

Instructions improve generation, but validators provide the guarantee. A compiler accepts many architecturally invalid designs, so successful compilation alone is not a factory quality gate.

### ASP.NET Core Reference Responsibilities

Choose and document one responsibility model in each target profile. The following model is the ASP.NET Core reference profile, not part of the technology-agnostic kernel:

| Project or layer | Owns | Must not contain |
| --- | --- | --- |
| `Api` | HTTP binding, authorization, invocation of one application use case, and translation of results to HTTP responses | EF queries, business rules, persistence entities, or integration implementations |
| `Contracts` | Explicit request, response, and error DTOs, including JSON compatibility metadata | Domain behavior or database entities |
| `Application` | Commands, queries, use cases, orchestration, validation, and interfaces for external dependencies | ASP.NET controllers or EF Core implementations |
| `Domain` | Entities, value objects, invariants, domain services, and domain events | ASP.NET Core, EF Core, or legacy transport concerns |
| `Infrastructure.Persistence` | `DbContext`, EF configurations, migrations, and repository implementations where the profile requires repositories | HTTP DTOs or controller behavior |
| `Infrastructure.Integrations` | Adapters for external APIs, queues, storage, and email | Core business decisions |
| `Compatibility` | Temporary legacy casing, null handling, error envelopes, and status-code translation | New domain rules or unrelated shared utilities |
| `CompositionRoot` | Dependency-injection registration and implementation wiring | Business logic |

This is a profile choice, not a universal software-engineering law. For example, a profile may use application handlers instead of services, or treat EF Core as the repository and unit of work instead of adding generic repositories. Make the choice explicit so an agent does not select the shortest compilable pattern from unrelated public examples.

Every compatibility component must record:

- The stable migration ID.
- The legacy behavior being preserved.
- A test that proves the compatibility behavior.
- An owner.
- A removal criterion.

Without these fields, `Compatibility` becomes a permanent dumping ground rather than a controlled migration boundary.

### Golden Slice and Agent Instructions

Include one representative, tested slice in the golden solution. For the ASP.NET Core profile, it should demonstrate the complete approved path from contract and thin controller through the application use case to persistence or integration adapters, including mapping, errors, telemetry, and tests. Other target profiles should demonstrate their equivalent boundaries. Concrete nearby examples often influence generated code more strongly than distant prose, so every example must comply with its profile.

## Evidence-to-Control Learning Loop

Treat evidence as a governed factory input, not a project archive. For each defect, mismatch, rollback, repeated review comment, performance regression, or unexpected integration cost:

1. Link the observation to migration, profile, specification, implementation, and evidence versions.
2. Classify the root cause and why existing controls failed to prevent or detect it earlier.
3. Repair the current slice with the narrowest safe change.
4. Decide whether the finding generalizes across slices or profiles.
5. Update the earliest effective reusable control: extractor, schema, template, profile, golden solution, generator, test, validator, gate, alert, or runbook.
6. Validate the control against the triggering case and relevant regression corpus.
7. Version the asset and assess in-flight slices for revalidation or adoption.

Use a lesson record with an owner and closure evidence. A retrospective action without a changed control, explicit non-generalization decision, or verified outcome remains open.

## Integration and Optimization Reviews

Each slice should search for and use compatible target capabilities before introducing new code. Local slice completion requires solution-wide integration, architecture, contract, security, and operational checks.

At the end of each migration wave:

- Review duplication, workarounds, profile deviations, and recurring failure categories.
- Consolidate only behavior whose shared semantics and ownership are proven.
- Remove compatibility paths whose decommission criteria are satisfied.
- Optimize measured query, integration, resource, latency, reliability, and operational bottlenecks.
- Promote repeated manual review findings into automated controls.
- Update baselines and feed validated changes into the next wave.

At target-profile releases, review cross-cutting architecture and platform changes separately from slice delivery so in-flight migrations can adopt them deliberately.

Keep repository-wide instructions concise and point to the target profile as the source of truth. Add path-specific instructions only where a project needs more precise constraints. Instructions should require an agent to stop and report a fit-gap when the profile does not cover a decision instead of inventing a new project or dependency.

After the factory assets exist, an endpoint task can be reduced to:

> Implement migration slice `orders-017` using target profile `aspnet-migration-v1.2`. Follow the golden slice. Do not introduce projects, dependencies, or patterns outside the profile. Run the full factory validation command. Stop and report any unresolved fit-gap decision.

The task does not need to restate the standard architecture.

### Enforce the Contract

Use architecture tests and, where necessary, custom Roslyn analyzers to make invalid implementations fail the build. Configure built-in .NET analyzers through `.editorconfig`, but do not expect them to enforce project-specific layering by themselves.

At minimum, reject:

- References from `Domain` to ASP.NET Core or EF Core.
- References from `Application` to infrastructure projects.
- Controllers depending on `DbContext`, repository implementations, or integration adapters.
- Public controller signatures exposing persistence entities.
- `SaveChanges` calls outside the persistence boundary.
- References from `Domain` to compatibility types.
- Project or package dependencies not declared by the target profile.
- Migration slices missing required architecture, contract, or compatibility tests.

Run these checks locally and in CI. A checklist remains useful for review, but it should not be the first mechanism that detects a rule a machine can enforce.

## Automation Boundaries

### Good Candidates for Automation

- Route and dependency extraction.
- Schema metadata capture.
- DTO and interface scaffolding.
- Basic mapping and controller skeletons.
- Test skeletons from endpoint specifications.
- Static architecture checks.
- Contract capture and canonical comparison.
- Documentation indexes and progress dashboards.

### Always Review

- Business rules inferred from code.
- Authentication and authorization behavior.
- Transactions and concurrency.
- Data-loss or truncation behavior.
- Personally identifiable or confidential data handling.
- Error semantics used by clients.
- Generated SQL and external integration behavior.
- Any accepted difference from the legacy system.

Generated output should be labeled either **auto-mergeable** or **review-required** by rule category. Default to review-required.

## Factory Asset Repository

Keep reusable assets separate from customer evidence:

```text
factory/
  profiles/
    aspnet-migration-v1/
      target-profile.yaml
      dependency-rules.md
  templates/
    dotnet-migration-solution/
      GoldenMigration.sln
      src/              # Golden endpoint slice and project boundaries
      tests/
        GoldenMigration.Architecture.Tests/
  schemas/           # Intermediate model schemas
  extractors/        # Read-only discovery tools
  generators/        # Deterministic scaffolding
  examples/          # Fictional or synthetic examples
  rules/
    compatibility-rules.yaml
  metrics/           # Measurement definitions, no customer data
.github/
  copilot-instructions.md
  instructions/      # Optional path-specific instructions
  prompts/            # Reusable migration tasks
  workflows/
    validate-playbook.yml
AGENTS.md             # Tool-independent repository guidance
scripts/
  validate_playbook.py
```

Customer-specific inventories, source captures, credentials, designs, and reports remain in repositories owned by that customer or organization.

## Governance Roles

| Role | Responsibility |
| --- | --- |
| Portfolio owner | Prioritizes applications and accepts business risk |
| Factory owner | Maintains profiles, automation, templates, and metrics |
| Application owner | Confirms behavior, callers, and decommissioning |
| Migration engineer | Implements slices and resolves fit-gap items |
| Reviewer | Validates architecture, security, and generated output |
| Test owner | Owns contract corpus, parity evidence, and reconciliation |
| Platform/operator | Owns deployment, observability, rollback, and support |

One person may hold several roles, but every responsibility needs a named owner.

## Quality Gates

A slice should not advance unless its gate is satisfied:

1. **Discovery gate**: all routes and dependencies are accounted for.
2. **Specification gate**: observable behavior and unknowns are documented.
3. **Testability gate**: the reviewed harness runs against the legacy baseline, detects a controlled known-bad result, and records limitations and approved differences before target coding.
4. **Change-control gate**: the starting revision, test-asset checkpoint, branch or worktree, review ownership, and required Git checks are recorded.
5. **Build gate**: target code compiles and architecture checks pass.
6. **Verification gate**: tests pass and unexplained mismatches are zero.
7. **Security gate**: data handling, auth, dependencies, and secrets are reviewed.
8. **Operational gate**: probes, logs, metrics, alerts, capacity, and rollback work.
9. **Cutover gate**: owners approve routing and reconciliation evidence.
10. **Decommission gate**: soak period, archival, access removal, and cost shutdown complete.

## Metrics

Measure outcomes rather than generated line counts:

- Lead time from intake to cutover.
- Discovery completeness and unknown count.
- Cycle time per migration slice.
- Percentage of generated output accepted without rework.
- Defects by origin: discovery, specification, generation, implementation, or rollout.
- Differential test match rate and unexplained mismatch count.
- Rollback frequency and mean recovery time.
- Post-cutover incidents and escaped contract defects.
- Legacy infrastructure retired and operating cost removed.
- Reuse rate of factory rules and components.
- Repeated-defect rate by root-cause category.
- Time from evidence capture to validated control improvement.
- Percentage of lessons converted into executable controls.
- Temporary duplication created, consolidated, and overdue.
- Target-profile adoption and revalidation status across active migrations.

Never use velocity metrics to pressure teams into accepting unexplained behavior.

## Maturity Model

| Level | Characteristics |
| --- | --- |
| 1. Ad hoc | Each migration invents its own process and architecture |
| 2. Repeatable | Shared checklists, templates, and target architecture |
| 3. Defined | Stable IDs, intermediate model, explicit gates, reusable test harness |
| 4. Automated | Extractors, generators, validators, and dashboards support the workflow |
| 5. Optimizing | Metrics and retrospectives continuously improve rules and profiles |

Start at level 2. Automate only after the manual process has produced a stable, reviewed pattern.

## Starter Status and Next Backlog

This repository now includes:

- A versioned ASP.NET Core target profile and dependency rules.
- Compatibility metadata rules.
- A compilable golden solution with an endpoint slice and executable architecture checks.
- Repository instructions for AI agents.
- Standard application, endpoint, workload, checklist, and traceability templates.
- A Python validator and CI workflow for YAML, required assets, local links, the golden build, and architecture checks.
- A canonical comparison specification.

The next factory backlog is:

1. Define and validate the intermediate migration model schema.
2. Build read-only extractors for routes, dependencies, schema metadata, jobs, queues, and files.
3. Implement the reusable canonical HTTP comparator described in Phase 5B.
4. Make fit-gap and approved-deviation records machine-readable and validated.
5. Add deterministic publication-safety and secret-scanning jobs to CI.
6. Build a generator that instantiates and renames the golden solution without changing its dependency graph.
7. Extend architecture validation from the golden solution to generated target solutions.
8. Pilot the factory on one small representative application slice and measure rework before scaling.
