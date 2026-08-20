# Lessons Learned from Legacy API Modernization

These lessons are intentionally organization-neutral. They describe repeatable engineering practices without exposing source-system names, internal infrastructure, customer data, or proprietary implementation details.

## 1. Treat Observable Behavior as the Initial Contract

A migration can be internally cleaner and still fail if clients observe different routes, status codes, field casing, null handling, ordering, date formats, or error envelopes.

Before implementation:

1. Capture the route and input sources.
2. Record representative success and error responses.
3. Identify database and filesystem side effects.
4. Separate intentional behavior from accidental framework behavior.
5. Decide which quirks must be preserved and which deviations require approval.

Contract parity is a transition strategy, not a permanent architectural goal. Isolate compatibility behavior so it can be retired after consumers move.

## 2. Specifications Reduce Repeated Archaeology

Reading the legacy controller is not enough. Behavior is often distributed across route registration, middleware, repositories, database defaults, triggers, serializers, and deployment configuration.

A useful endpoint specification links:

- Legacy route and implementation references.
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
| Contract | Stable HTTP shape, status, casing, and serialization |
| Differential | Compare old and new implementations over the same sanitized corpus |
| Operational | Health probes, configuration, deployment, rollback, and observability |

For write endpoints, compare both the response and persisted state. Use snapshot, execute, verify, and restore patterns so tests remain repeatable.

## 5. Classify Differences Explicitly

A binary match/mismatch report creates pressure to hide harmless framework differences. Use three categories:

1. **Match**: behavior is equivalent.
2. **Approved deviation**: behavior differs for a documented reason and has an owner.
3. **Mismatch**: unexplained difference that blocks cutover.

Approved deviations must be narrow, reviewable, and linked to a decision record. The unexplained mismatch count must be zero before cutover.

## 6. Keep the Target Architecture Boring

Migration already carries high behavioral risk. Prefer established patterns and a small number of clear boundaries:

- Thin HTTP adapters.
- Application services for orchestration.
- Domain types for stable business rules.
- Repository abstractions for data access.
- Infrastructure adapters for databases, files, and external services.
- Explicit transport contracts.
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
