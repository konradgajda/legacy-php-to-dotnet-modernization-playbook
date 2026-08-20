# Migration Workflow

## Evidence-Led Sequence

Starting with EF Core can be efficient for schema discovery, but starting with EF as the design
source creates schema-shaped APIs and leaks persistence concerns. Use this sequence instead.

### 1. Select One Slice

Choose one endpoint or tightly coupled endpoint group. Record routes, consumers, data stores,
side effects, risk, ownership, source revision, and selected profile versions.

Validate `migration-input.json`, start only its declared local Docker dependencies, and create
the slice workspace. Owner-supplied input identifies safe fixtures; it does not replace runtime
and source discovery. Run `validate_slice.py <slice-directory> --phase scaffold` before discovery.

`bootstrap` creates only the analysis workspace. It must not generate target projects.

### 2. Analyze The Legacy System

Trace the route and middleware through controllers, services, queries, database objects,
integrations, side effects, error paths, deployment assumptions, identity boundaries, and
existing operational signals. Record this in `legacy-analysis.md`. Source reading forms
hypotheses; runtime probes establish observable behavior.

Document behavior that is absent, gateway-owned, unsafe, ambiguous, or intentionally planned for
a later stage. Do not translate an accidental legacy structure directly into target projects.

### 3. Characterize And Prove The Contract

Capture method, path, query, headers, auth, accepted media types, body binding, status codes,
JSON names/types/order/nulls, errors, side effects, and dependency failures. Distinguish observed
behavior from intended behavior.

Build a reusable harness and sanitized fixtures. Run it against PHP, save the baseline, then
alter an expected result and prove the comparator rejects it. Target coding starts only after
this known-bad check succeeds.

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

Implement purpose-specific EF repositories and external adapters. Project only required columns,
parameterize queries, propagate cancellation, make transaction boundaries explicit, and return
write outcomes that detect concurrency or disappearance.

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

Persist the resulting reports under the slice, update `quality-results.json` and
`evidence/manifest.json`, then run `validate_slice.py <slice-directory> --phase complete`. The
gate fails on unresolved required fields, missing evidence files, unapproved mismatches,
unrestored write fixtures, failed build/tests/architecture, coverage or Sonar failures,
high/critical vulnerabilities, detected secrets, and latency/allocation budget regressions.

Add a reproducing test before fixing each mismatch. Do not normalize a legacy quirk silently.

### 13. Release And Learn

Define observability, rollout, rollback, data reconciliation, and ownership before promotion.
When enterprise pipelines, infrastructure, hosting, or environment access are owned externally,
record the owning team, service-management request, required acceptance evidence, and current status.
Do not substitute speculative organization-specific deployment files for that governed handoff.
After release, turn recurring defects or review comments into a changed profile, template,
validator, generator, or test. A retrospective note alone is not a factory improvement.

Keep triggering evidence in its authorized private repository. Publish only a newly written,
organization-neutral lesson and reusable control. Record the lesson's publication disposition and
run `python3 scripts/validate_publication.py .` with the private denylist before a public push.

## Definition Of Done

- Contract and side effects are traceable to legacy evidence.
- The target architecture is traceable to reviewed legacy analysis and compared alternatives.
- Known-bad detection proves the harness can fail.
- Every staged capability has an owner, safeguards, target stage, review date, and acceptance criteria.
- Every legacy quirk has a preserve/change/unresolved decision.
- Architecture dependencies conform to the target profile.
- Controllers, DTOs, use cases, repositories, and mappings respect ownership boundaries.
- Required tests pass against sanitized fixtures and the target environment.
- The slice completion validator passes against persisted evidence and measured quality results.
- Logs, health checks, metrics/traces, rollback, and recovery are addressed.
- Controlled warning/error scenarios prove proactive diagnostic signals and correlation work.
- Compatibility items have owners and removal criteria.
- No credentials, personal data, or production payloads are committed.
- Publication validation and human provenance/licensing review pass for public artifacts.
