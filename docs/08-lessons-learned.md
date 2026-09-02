# Lessons Learned from Legacy System Modernization

These lessons are intentionally organization-neutral. They describe repeatable engineering practices without exposing source-system names, internal infrastructure, customer data, or proprietary implementation details.

## 1. Treat Observable Behavior as the Initial Contract

A migration can be internally cleaner and still fail if clients observe different routes, status codes, field casing, null handling, ordering, date formats, or error envelopes.

Before implementation:

1. Capture the route and input sources.
2. Record representative success and error responses.
3. Identify database and filesystem side effects.
4. Separate intentional behavior from accidental framework behavior.
5. Decide which quirks must be preserved and which deviations require approval.

Swagger/OpenAPI and generated examples are discovery inputs, not runtime authorities. Automated or
AI-assisted documentation comparison may efficiently identify candidate differences, but each
candidate must be confirmed against the runnable source and target using the same sanitized fixture.
Do not change a replacement API to imitate stale documentation when its observable behavior already
matches the source runtime. Test documentation quality separately because runtime differential tests
cannot detect missing request bodies, response declarations, or schema metadata.

Contract parity is a transition strategy, not a permanent architectural goal. Isolate compatibility behavior so it can be retired after consumers move.

## 2. Specifications Reduce Repeated Archaeology

Reading the legacy controller is not enough. Behavior is often distributed across route registration, middleware, repositories, database defaults, triggers, serializers, and deployment configuration.

A useful slice specification links:

- Legacy route, trigger, interface, workflow, and implementation references.
- Request sources and validation rules.
- Response and error shapes.
- Data reads, writes, and side effects.
- Known quirks and accepted deviations.
- Target implementation and test evidence.

Give every migration unit a stable identifier. Use it in specifications, backlog items, pull requests, tests, and rollout records.

## 3. Inventory the Data Semantics, Not Only the Schema

Schema generation does not capture runtime semantics. Typical migration traps include:

- Relaxed versus strict database modes.
- Zero or sentinel dates.
- Unsigned numeric types.
- Empty string versus null behavior.
- Case-insensitive database comparisons versus case-sensitive application comparisons.
- Silent string truncation.
- Cross-schema joins.
- Trigger-populated values and implicit defaults.

Test representative production-like values, including malformed and historical records. Never copy real personal or confidential data into a public test fixture.

## 4. Write Tests at Several Boundaries

No single test category provides enough confidence.

| Test type | Primary purpose |
| --- | --- |
| Unit | Business rules, validation, mapping, and compatibility helpers |
| Integration | Database behavior, mappings, transactions, filesystem, and external adapters |
| Contract | Stable interface shape, status, schema, casing, serialization, and consumer expectations |
| Differential | Compare old and new implementations over the same sanitized corpus |
| Operational | Health probes, configuration, deployment, rollback, and observability |

For write endpoints, compare both the response and persisted state. Use snapshot, execute, verify, and restore patterns so tests remain repeatable.

## 5. Classify Differences Explicitly

A binary match/mismatch report creates pressure to hide harmless framework differences. Use three categories:

1. **Match**: behavior is equivalent.
2. **Approved deviation**: behavior differs for a documented reason and has an owner.
3. **Mismatch**: unexplained difference that blocks cutover.

Approved deviations must be narrow, reviewable, and linked to a decision record. The unexplained mismatch count must be zero before cutover.

## 6. Keep the Target Architecture Stable and Profile-Defined

Migration already carries high behavioral risk. Prefer established patterns and a small number of clear boundaries:

- Thin interface adapters.
- Application use cases for orchestration.
- Domain types for stable business rules.
- Profile-approved data-access boundaries.
- Infrastructure adapters for databases, files, and external services.
- Explicit interface and transport contracts.
- A dedicated compatibility boundary for temporary legacy behavior.

Avoid introducing a new framework, message bus, datastore, or architectural style unless the migration genuinely requires it.

## 7. Preserve Rollback Until Evidence Says Otherwise

Rollback is a capability, not a document. Verify that routing can return traffic to the old system, database changes remain compatible, and operators know the trigger conditions.

Retire rollback only after:

- The agreed soak period has completed.
- Operational metrics are stable.
- Reconciliation reports show no unexplained drift.
- Support teams can diagnose the new system.
- The business owner accepts decommissioning.

## 8. Production Readiness Is Separate from Code Completion

Passing endpoint tests does not prove production readiness. Track these gates separately:

- Authentication and authorization.
- Secret management.
- Structured logs and correlation IDs.
- Metrics and traces.
- Rate limiting and abuse controls.
- Dependency and vulnerability scanning.
- Capacity and load tests.
- Backup, restore, RTO, and RPO.
- Deployment promotion and rollback.
- Ownership and support runbooks.

A migration slice can be behaviorally complete while the service remains operationally incomplete.

## 9. AI Accelerates Work Only with Strong Evidence

AI is effective for inventory, code explanation, scaffolding, test generation, and pattern detection. It is unsafe as an unreviewed source of truth.

Require AI-assisted changes to cite repository evidence, preserve traceability, and pass the same tests and reviews as human-written work. Never send secrets, personal data, internal documents, or proprietary source to tools that are not approved for that data classification.

## 10. Capture Knowledge Without Publishing Customer Material

Project evidence and reusable methodology belong in different places.

Keep inside the owning organization:

- Source documents and meeting notes.
- Internal URLs, hostnames, accounts, resource identifiers, and topology.
- Customer-specific low-level designs.
- Production samples and personal data.
- Proprietary code and screenshots.

Suitable for a public playbook after review:

- Generalized process guidance.
- Empty templates.
- Fictional examples.
- Tool-agnostic checklists.
- Lessons expressed without identifying details.

When in doubt, keep the source private and publish only a freshly written abstraction of the lesson.

## 11. Migration Slices Are Integrated Increments, Not Islands

An endpoint, screen, job, consumer, or file flow is a useful delivery and rollback boundary. It is not permission to create a private architecture.

Before adding code, search the target system for existing domain rules, contracts, adapters, services, and extension points. Reuse them when semantics, ownership, lifecycle, security, and operational requirements match. When similarity remains uncertain, keep a narrow local implementation and record the fit-gap instead of forcing a premature shared abstraction.

Every slice must pass both local verification and solution-wide regression and architecture checks. Record temporary duplication and review it across migration waves.

## 12. Evidence Must Become a Durable Control

A defect report or retrospective note is not yet a factory lesson. Classify the root cause and change the earliest practical control that could prevent or detect recurrence:

- Discovery gap -> extractor or inventory rule.
- Specification gap -> template, schema, or required evidence.
- Architecture gap -> target profile, golden solution, or architecture validator.
- Implementation pattern gap -> generator, instruction, or approved example.
- Verification gap -> contract, differential, integration, or operational test.
- Deployment or recovery gap -> quality gate, alert, or runbook.

Version the changed asset, validate it against the triggering case, and decide whether in-flight slices require rechecking. A lesson is complete only when a reusable control changes or an explicit decision records why the finding is not generalizable.

For executable PHP-to-ASP.NET slices, keep reviewed reasoning in `lessons.md` and the searchable
status, context, root cause, disposition, asset change, and verification in
`learning-records.json`. Do not promote correlations or unresolved hypotheses into reusable rules.
At the beginning of a later slice, retrieved lessons are candidate hypotheses; current source and
runtime evidence must confirm applicability.

## 13. Integrate and Optimize Periodically

Parity-first delivery reduces immediate risk, but leaving all consolidation and optimization until the end creates another modernization project.

- **Every slice**: integrate through existing target boundaries, run solution-wide checks, and record duplication, workarounds, and performance evidence.
- **Every wave**: consolidate proven common behavior, remove eligible compatibility code, optimize measured bottlenecks, and automate repeated review findings.
- **Every target-profile release**: review architecture, dependencies, platform versions, security, observability, deployment defaults, golden solutions, and validators.

Do not optimize from intuition alone, and do not preserve demonstrably harmful behavior merely because it matches the legacy implementation. Use measured evidence, explicit ownership, and reversible changes.

## 14. Treat Delivery as a Versioned Contract

Application structure and platform realization change for different reasons. Keep technology-target
rules separate from a selected platform profile, but do not reduce delivery to an informal handoff.

A reusable delivery contract should require:

- One immutable application artifact built once and promoted without rebuilding.
- Traceability from source revision through image digest, deployment package, configuration, and release.
- Deterministic rendering and validation of the exact deployment manifest before a platform change.
- Explicit separation of non-secret configuration, secret references, and private environment input.
- Startup, readiness, and liveness checks aligned with real application and dependency semantics.
- A failed rollout or smoke check to block promotion automatically.
- Tested application rollback plus separate schema-compatibility, reconciliation, backup, and restore controls.
- Recorded owners, approvals, exceptions, expiry dates, and per-environment acceptance evidence.

An internal reference implementation can reveal these invariants, but its files are not reusable
public assets. Rewrite the invariant from first principles and validate it with synthetic examples.

## 15. Measure Freedom to Change, Not Only Technical Parity

A migration creates durable value when consumers keep the behavior they need while implementations
and consumers can evolve independently. Record not only latency and defect rates, but also systems,
repositories, consumers, and coordinated deployments affected by a representative change.

Stable V1 compatibility, an optional deliberate V2 contract, application-owned ports, replaceable
adapters, and controlled routing can reduce the future blast radius. Validate this with a synthetic
change-impact exercise and consumer-usage telemetry rather than claiming architectural flexibility
from the presence of interfaces alone. Proxy and ingress remain a routing control plane; business
decisions stay in application or domain policy.

## 16. Add Advanced Capabilities Only When Evidence Pays for Their Cognitive Load

Event brokers, real-time client updates, streaming, binary protocols, caches, specialized read
models, and multi-agent parallelism are optional capabilities, not default proof of modernity.
Select them when workload semantics and measurements justify their operational and learning cost.

Keep the common path simple, provide controlled extension points, and test how quickly another
competent developer can make a safe change. The profile can contain advanced capabilities while its
golden path exposes only the complexity required by the selected workload.
