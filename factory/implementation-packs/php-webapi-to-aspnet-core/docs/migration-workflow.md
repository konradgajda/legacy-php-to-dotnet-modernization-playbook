# Migration Workflow

## Evidence-Led Sequence

Starting with a database-first ORM snapshot is an approved discovery prerequisite when it makes the
legacy data model visible. Generate it into the authorized analysis workspace and treat it as
evidence, not target architecture. Starting with generated EF types as the design source creates
schema-shaped APIs and leaks persistence concerns. Use this sequence instead.
The [local database-first and integration workflow](local-database-and-integration-workflow.md)
expands this sequence for backup restores, Docker/WSL execution, incremental LINQPad tests, and
temporary file-transfer adapters.

### 1. Select One Slice

Choose one endpoint or tightly coupled endpoint group. Record routes, consumers, data stores,
side effects, risk, ownership, source revision, and the exact selected profile IDs and versions.

Search reviewed lessons in the authorized migration repository using the observed stack, dependency,
symptom, and capability. Record applicable lesson IDs as hypotheses and the probes that will confirm
or reject them; do not assume a previous root cause applies without current evidence.

For the first pilot, choose a small representative walking skeleton rather than merely the easiest
GET. It should exercise the important risks that the profile claims to handle: authentication,
validation, database access, expected failure outcomes, compatibility, observability, and at least
one write or transaction when the workload contains writes. After that pilot, sequence slices by
risk, business value, dependency, and learning value.

Validate the owner request context first, then its linked `migration-input.json`. Confirm that the
request authorizes the selected task, paths, commands, models, budget, autonomy, and maximum phase.
Start only declared local Docker dependencies and create the slice workspace. Owner-supplied input
identifies safe fixtures; it does not replace runtime and source discovery. Run
`validate_slice.py <slice-directory> --phase scaffold` before discovery.

`bootstrap` creates only the analysis workspace. It must not generate target projects.

### 2. Analyze The Legacy System

Record every Swagger, OpenAPI, controller-derived, and consumer contract with an immutable revision.
Treat each as a hypothesis: classify every difference found against the runnable legacy API instead
of silently choosing documentation or code as authoritative.

Documentation-diff and AI-assisted comparison output is a candidate-finding queue, not an
implementation backlog. Before accepting a reported shape, key, type, nullability, required-field,
or status-code defect, run the same sanitized case against both runtimes and classify the result as
runtime mismatch, documentation-only mismatch, approved deviation, or unresolved. Never alter the
target runtime solely to match a generated example. Run an independent generated-OpenAPI gate for
paths, parameters, request bodies, media types, responses, schemas, and nullability because runtime
parity cannot observe missing documentation metadata.

When database-first inspection is needed, run the declared discovery scaffold command before target
design. Its output remains outside target projects:

```bash
python3 scripts/migration_factory.py run-stage migration-input.json \
  --slice <slice-id> --stage persistence-discovery
```

Trace the route and middleware through controllers, services, queries, database objects,
integrations, side effects, error paths, deployment assumptions, identity boundaries, and
existing operational signals. Record this in `legacy-analysis.md`. Source reading forms
hypotheses; runtime probes establish observable behavior.

When source or documentation is unavailable, use black-box characterization and state the resulting
confidence boundary. Sampling every accessible database row does not replace testing distinct input,
identity, data-state, and dependency-failure partitions.

Document behavior that is absent, gateway-owned, unsafe, ambiguous, or intentionally planned for
a later stage. Do not translate an accidental legacy structure directly into target projects.

### 3. Characterize And Prove The Contract

Capture method, path, query, headers, auth, accepted media types, body binding, status codes,
JSON names/types/order/nulls, errors, side effects, and dependency failures. Distinguish observed
behavior from intended behavior.

Build a reusable harness and sanitized fixtures. Run it against PHP, save the baseline, then
alter an expected result and prove the comparator rejects it. Target coding starts only after
this known-bad check succeeds.

Execute the owner-declared commands through Factory so exact commands, input and contract hashes,
output, and revisions become receipts:

```bash
python3 scripts/migration_factory.py run-stage migration-input.json --slice <slice-id> --stage legacy-characterization
python3 scripts/migration_factory.py run-stage migration-input.json --slice <slice-id> --stage known-bad
```

Create explicit happy and unhappy scenarios from every reachable branch. Persist HTTP observations,
source database state, resulting database state, and classification as JSON. Keep accepted LINQPad
harnesses as regression assets and run focused cases during implementation after each behavior
change.

### 4. Decide The Target Architecture

Use the legacy analysis, contract evidence, risks, and operational requirements to compare target
options. Update the LLD and ADR with required responsibilities, dependency direction, data and
transaction boundaries, security, logging, metrics, traces, health, rollout, and rollback.

Evaluate the reference target profile as `fit`, `adapt`, or `reject`. Select only components that
the evidence justifies. Record rejected alternatives. An adapted or rejected profile is a normal
fit-gap outcome, not permission to improvise undocumented projects or dependencies.

Record the platform decision independently: no platform selected yet, an externally owned delivery
handoff, or a versioned platform profile evaluated as `fit`, `adapt`, or `reject`. A target-profile
fit does not imply that identity, networking, storage, configuration, secrets, policy, deployment,
rollback, or recovery fit the platform. Do not author deployment assets until the platform choice
and ownership are reviewed.

Record every intentional omission in `design-review.json`. A deferred capability such as extra
identity support must have a reason, owner, target stage, review date, temporary safeguards,
monitoring, acceptance criteria, and explicit approval.

### 5. Plan And Approve Implementation

Write ordered, reviewable increments in `implementation-plan.md`, each with dependencies, a
focused falsifiable check, and rollback. Define stable structured events, severity, correlation,
redaction, anomaly signals, alert ownership, and normal versus time-bounded diagnostic verbosity
in `observability-plan.md`.

Run:

```bash
python3 scripts/validate_slice.py migration/slices/<slice-id> --phase design
```

No target project, controller, EF model, or implementation code may be generated before this gate
passes and `approval.approvedForImplementation` is true.

### 6. Scaffold The Approved Target

For an exact fit with the ASP.NET Core reference profile, run:

```bash
python3 scripts/migration_factory.py scaffold-target migration-input.json --slice <slice-id>
```

For `adapt`, scaffold only the projects and references listed in the approved plan. For `reject`,
use the selected target profile. Re-run design review whenever new legacy evidence changes the
architecture assumptions.

### 7. Inspect And Scaffold Persistence

Reverse-engineer only the tables/views needed by the slice into
`Infrastructure.Persistence/Generated`. Record provider version, server behavior, SQL mode,
collation, defaults, triggers, zero dates, precision, and transaction assumptions.

Treat generated EF entities as database adapters, not domain or contract models. Commit generated
output separately from hand-written behavior when repository policy permits.
Regenerate the approved target model from the reviewed command; never copy the discovery snapshot.

A repository or persistence adapter is expected when the use case requires database access, but its
application-owned port is derived from the real read/write requirement. Reads expose narrow projected
models with filtering, ordering, paging, and cardinality made explicit. Writes expose intent-specific
operations, transaction expectations, and not-found/concurrency outcomes. The generated EF model may
implement those operations; it does not define their public shape.

Run the generated target in its declared local container environment. Unit tests may mock integration
ports, but each material adapter also needs realistic integration evidence, such as a disposable SFTP
service for a temporary SFTP adapter.

### 8. Define Contracts And Controller Skeleton

Create request, response, and error DTOs from the characterized contract. Add serialization
metadata and contract tests. A controller skeleton may now establish routing, authorization,
documented responses, and one application port invocation. It contains no temporary SQL or
business logic.

### 9. Implement The Use Case

Define the application input, result outcomes, and minimal persistence/integration ports. Put
business invariants in Domain only when they are genuinely reusable policy. Unit-test every
outcome and cancellation/validation path.

### 10. Implement Adapters

Implement purpose-specific EF persistence ports/adapters and external adapters. Project only required columns,
parameterize queries, propagate cancellation, make transaction boundaries explicit, and return
write outcomes that detect concurrency or disappearance.

For a replaceable file dependency, define the application-required read/store semantics in an
Application port and keep local-directory, SFTP, or object-storage implementations in
Infrastructure.Integrations. CompositionRoot injects one approved implementation. Run the same
provider-neutral conformance suite against each adapter and record any semantic fit-gap rather than
hiding provider differences behind a generic filesystem interface.

For writes, restore the same `T0` snapshot before calling each implementation. Compare the legacy
result state with the target result state, then restore `T0` in `finally`. Sequentially mutating a
shared row without reset is order-dependent and is not acceptable parity evidence.

### 11. Map And Preserve Compatibility

Add pure mapping extensions at the correct boundary. Put legacy-only timestamp, serialization,
binding, zero-date, empty-string, or error quirks in `Compatibility` and attach a removal record.

### 12. Verify

Run, in order:

1. Application/domain unit tests.
2. Architecture dependency tests.
3. HTTP contract tests.
4. Database/integration tests.
5. Differential tests against the accepted PHP baseline.
6. Security, performance, resilience, and recovery checks proportional to slice risk.

During implementation, keep endpoint documentation and the LLD current. Record cross-cutting,
security, compatibility, or threshold deviations in ADRs immediately. Run architecture validation,
coverage, Sonar new-code analysis, dependency/secret scans, and measured latency/allocation gates
before the endpoint checkpoint is pushed.

Persist the resulting reports under the slice and execute each promotion check through
`record_evidence.py` so its command, exit code, versions, output, and artifact hashes are recorded.
Update `quality-results.json`, `factory-metrics.json`, and `evidence/manifest.json`. Record actual
elapsed time, human effort, rework, defects detected before release, and escaped defects. A comparison
baseline must identify its measurement method, reference, and comparable scope. When no defensible
baseline exists, use `not-available`; do not estimate gain. Derive the gain fields and aggregate
report with:

```bash
python3 scripts/learning_report.py migration/slices --update \
  --output migration/learning-report.json
```

Then run
`validate_slice.py <slice-directory> --phase complete`. The
gate fails on unresolved required fields, missing evidence files, unapproved mismatches,
unrestored write fixtures, failed build/tests/architecture, coverage or Sonar failures,
high/critical vulnerabilities, detected secrets, and latency/allocation budget regressions.
`factory-metrics.json` also records request-context identity, task outcomes, local-worker and
cloud-supervisor invocations, reported cloud token usage and cost, retries, stop reason, and human
review time. Use zero for an unused route; do not estimate usage that the runtime cannot measure.

Add a reproducing test before fixing each mismatch. Do not normalize a legacy quirk silently.
After any refactoring, rerun the accepted LINQPad suites for all current and previously migrated
endpoints in the change's impact set. A shared transport, authorization, serialization, compatibility,
persistence, or integration change requires a correspondingly broader regression run. Keep the
accepted legacy baseline immutable unless a deliberate contract change is separately approved.

When all slices declared for a controller or capability are complete, run the cumulative gate:

```bash
python3 scripts/migration_factory.py capability-review migration-input.json --id <review-id>
```

Factory validates every declared slice as complete, then runs the declared solution-wide regression
and refactoring review command and writes a tamper-evident capability-review receipt.

### 13. Release And Learn

Define observability, rollout, rollback, data reconciliation, and ownership before promotion.
When enterprise pipelines, infrastructure, hosting, or environment access are owned externally,
record the owning team, service-management request, required acceptance evidence, and current status.
Do not substitute speculative organization-specific deployment files for that governed handoff.
When an approved platform profile is selected, build the release artifact once, promote its immutable
identity, render and validate the exact deployment input for each environment, fail on unresolved
configuration, verify rollout and health, and persist evidence before promotion. Platform rollback
does not replace schema compatibility, reconciliation, backup, or restore evidence.
After release, turn recurring defects or review comments into a changed profile, template,
validator, generator, or test. A retrospective note alone is not a factory improvement.

Before closing the slice, save confirmed and rejected root-cause reasoning in `lessons.md`. Store
confirmed, searchable outcomes in `learning-records.json` with evidence, applicability, disposition,
and verification. A confirmed lesson is closed only by a revalidated change to the earliest effective
reusable control or a reviewed `local-only` decision. A mismatch requires at least one reviewed
learning record. When no lesson is confirmed, record the reviewed reason in the closure instead of
inventing one. Future agents consult reviewed lessons only as hypotheses and validate them against the
new migration. Update a lesson when later evidence narrows, strengthens, or contradicts it.

Keep triggering evidence in its authorized private repository. Publish only a newly written,
organization-neutral lesson and reusable control. Record the lesson's publication disposition and
run `python3 scripts/validate_publication.py .` with the private denylist before a public push.

## Definition Of Done

- Contract and side effects are traceable to legacy evidence.
- The slice and evidence receipts identify the reviewed request-context ID, revision, and phase limit.
- The target architecture is traceable to reviewed legacy analysis and compared alternatives.
- Known-bad detection proves the harness can fail.
- Every staged capability has an owner, safeguards, target stage, review date, and acceptance criteria.
- Every legacy quirk has a preserve/change/unresolved decision.
- Architecture dependencies conform to the target profile.
- Controllers, DTOs, use cases, capability-specific ports/adapters, and mappings respect ownership boundaries.
- Required tests pass against sanitized fixtures and the target environment.
- Refactoring leaves every affected retained LINQPad endpoint regression green.
- The slice completion validator passes against persisted evidence and measured quality results.
- Logs, health checks, metrics/traces, rollback, and recovery are addressed.
- Controlled warning/error scenarios prove proactive diagnostic signals and correlation work.
- Confirmed issues and reusable root-cause knowledge are recorded in a reviewed lesson with a
  regression control and publication disposition.
- Compatibility items have owners and removal criteria.
- No credentials, personal data, or production payloads are committed.
- Publication validation and human provenance/licensing review pass for public artifacts.
