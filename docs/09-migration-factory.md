# Building a Migration Factory

A migration factory is a repeatable operating model for modernizing many applications or endpoints. It combines a standard artifact model, reusable automation, quality gates, and an improvement loop. It is not a code generator that replaces engineering judgment.

## Objectives

A migration factory should:

- Reduce discovery and setup cost for each new application.
- Make scope, risk, and progress measurable.
- Produce consistent target architecture and tests.
- Preserve traceability from legacy behavior to deployed replacement.
- Automate deterministic work while escalating ambiguous behavior to people.
- Improve after every migration wave.

## Factory Pipeline

```mermaid
flowchart LR
    Intake[Intake] --> Discover[Discover]
    Discover --> Model[Model and Enrich]
    Model --> Plan[Fit-Gap and Plan]
    Plan --> Build[Generate and Implement]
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
| Generate and Implement | Approved slice specification | Scaffolded and handwritten target code | Build and review pass |
| Verify | Old/new systems and sanitized corpus | Unit, integration, contract, differential, and operational evidence | Zero unexplained mismatches |
| Transition | Deployment and routing controls | Shadow, canary, cutover, rollback evidence | Soak criteria met |
| Learn and Improve | Metrics, defects, review notes | Updated rules, templates, automation, and lessons | Factory assets versioned |

## Intermediate Migration Model

The factory becomes scalable when discovery output is machine-readable. A minimal model should represent:

- Application and component identifiers.
- Endpoint method, route, auth, inputs, outputs, and callers.
- Controller, service, repository, query, and table relationships.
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
- Data-access strategy.
- Authentication and authorization integration.
- Logging, metrics, traces, and health checks.
- Test frameworks and coverage policy.
- Container, deployment, configuration, and secret conventions.
- Required security and compliance controls.

Version target profiles. Existing migrations should record which version produced their artifacts.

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
  profiles/          # Versioned target profiles
  schemas/           # Intermediate model schemas
  extractors/        # Read-only discovery tools
  generators/        # Deterministic scaffolding
  validators/        # Contract and architecture checks
  templates/         # Empty public-safe templates
  examples/          # Fictional or synthetic examples
  rules/             # Fit-gap and transformation rules
  metrics/           # Measurement definitions, no customer data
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
3. **Build gate**: target code compiles and architecture checks pass.
4. **Verification gate**: tests pass and unexplained mismatches are zero.
5. **Security gate**: data handling, auth, dependencies, and secrets are reviewed.
6. **Operational gate**: probes, logs, metrics, alerts, capacity, and rollback work.
7. **Cutover gate**: owners approve routing and reconciliation evidence.
8. **Decommission gate**: soak period, archival, access removal, and cost shutdown complete.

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

## Initial Backlog

1. Define the intermediate model schema.
2. Create one target profile for ASP.NET Core.
3. Standardize application inventory and endpoint specification templates.
4. Build read-only extractors for routes, dependencies, and schema metadata.
5. Build a canonical HTTP contract comparator.
6. Define fit-gap and approved-deviation workflows.
7. Add architecture and publication-safety validators.
8. Pilot the factory on one low-risk application.
9. Measure rework and update the factory before scaling.
