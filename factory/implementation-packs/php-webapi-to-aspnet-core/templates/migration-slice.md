# Migration Slice: <capability>

## Identity

- Slice ID: TODO_REQUIRED
- Request context ID/revision: TODO_REQUIRED
- Owner: TODO_REQUIRED
- Source revision: TODO_REQUIRED
- Target revision/branch: TODO_REQUIRED
- Source profile/version: TODO_REQUIRED
- Legacy contract artifact IDs/revisions: TODO_REQUIRED
- Database-first discovery receipt/output: TODO_REQUIRED
- Target profile/version: TODO_REQUIRED
- Platform decision/profile/version: TODO_REQUIRED (`not-selected`, `external-handoff`, or selected profile)
- Risk: TODO_REQUIRED (low / medium / high)

## Scope

- Business capability: TODO_REQUIRED
- Endpoints/jobs/events included: TODO_REQUIRED
- Explicitly excluded: TODO_REQUIRED or `None`
- Consumers and owners: TODO_REQUIRED

## Dependencies And Side Effects

- Databases/tables/views/triggers: TODO_REQUIRED
- External APIs/queues/files/email: TODO_REQUIRED or `None`
- Authentication/authorization: TODO_REQUIRED
- Transaction and consistency requirements: TODO_REQUIRED
- Sensitive-data classification: TODO_REQUIRED

## Test Strategy Gate

- Legacy harness command: TODO_REQUIRED
- Target harness command: TODO_REQUIRED
- Sanitized fixture version/location: TODO_REQUIRED
- Baseline evidence location: TODO_REQUIRED
- Comparator/canonicalization rules: TODO_REQUIRED
- Controlled known-bad change: TODO_REQUIRED
- Evidence that the harness rejected it: TODO_REQUIRED
- Known limitations: TODO_REQUIRED or `None`
- Reviewer/decision/date: TODO_REQUIRED

## Design Readiness Gate

- Legacy analysis: `legacy-analysis.md`
- Architecture decision and compared alternatives: `adr.md`
- Implementation plan: `implementation-plan.md`
- Observability and diagnostic verbosity plan: `observability-plan.md`
- Machine-readable review: `design-review.json`
- Design validation command: `python3 scripts/validate_slice.py migration/slices/TODO_REQUIRED --phase design`
- Approved for implementation by/date: TODO_REQUIRED

No target project or implementation code is generated before this gate passes.
Discovery-only ORM output may exist before this gate solely in the authorized analysis directory;
it must not be referenced or copied into target projects. The approved EF model is regenerated into
`Infrastructure.Persistence/Generated` after this gate.

## Deferred Capabilities

| ID | Capability | Reason | Owner | Target stage | Review date | Safeguards | Monitoring | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TODO_REQUIRED or `None` | | | | | | | | |

## Compatibility Decisions

| ID | Observed behavior | Preserve / change / unresolved | Reason | Test | Removal criterion |
| --- | --- | --- | --- | --- | --- |

## Enterprise Delivery Handoffs

Use this section when CI/CD, infrastructure, hosting, credentials, environment access, or another
delivery capability is owned outside the solution team. Use `None` when no handoff is required.

| ID | Capability | Owner | Service request / decision | Status | Expected evidence | Review date |
| --- | --- | --- | --- | --- | --- | --- |
| TODO_REQUIRED or `None` | | | | requested / in-progress / accepted / blocked / deferred | | |

## Target Design

- LLD: `lld.md`
- ADR/decision log: `adr.md`
- Contracts: TODO_REQUIRED
- Application use case and outcomes: TODO_REQUIRED
- Domain rules: TODO_REQUIRED or `None`
- Persistence ports/adapters: TODO_REQUIRED
- Integration ports/adapters: TODO_REQUIRED or `None`
- Mapping locations: TODO_REQUIRED
- Fit-gaps/profile deviations: TODO_REQUIRED or `None`

## Verification And Release

- Unit/architecture/contract/integration/differential commands: TODO_REQUIRED
- Coverage: line / branch / exclusions reviewed: TODO_REQUIRED
- Sonar quality gate, new-code issues, and security hotspots: TODO_REQUIRED
- Dependency and secret scan: TODO_REQUIRED
- Performance and resilience evidence: TODO_REQUIRED
- Latency p50/p95/p99, sample count, and environment: TODO_REQUIRED
- Allocated bytes and GC evidence: TODO_REQUIRED
- Observability and alerts: TODO_REQUIRED
- Structured warning/error scenarios and correlation/redaction evidence: TODO_REQUIRED
- Immutable artifact, rendered deployment input, rollout, health, and promotion evidence: TODO_REQUIRED or `Not selected by this slice`
- Normal log level and audited, time-bounded diagnostic override: TODO_REQUIRED
- Rollout: TODO_REQUIRED
- Rollback: TODO_REQUIRED
- Data recovery/reconciliation: TODO_REQUIRED
- Evidence manifest: `evidence/manifest.json`
- Lessons and factory controls changed: `lessons.md`
- Definition-of-done reviewer: TODO_REQUIRED
