# Migration Slice Checklist

- Migration ID:
- Pull request:
- Starting revision:
- Test-assets revision:
- Working branch/worktree:
- Owner:
- Reviewer:

## Discovery

- [ ] Legacy route and implementation references are recorded.
- [ ] Callers and input sources are known.
- [ ] Database, filesystem, queue, and external side effects are known.
- [ ] Success, business-error, and framework-error behavior is captured.
- [ ] Authentication and authorization allow/deny behavior is captured.
- [ ] Data classification is recorded; fixtures are synthetic or approved.
- [ ] Legacy evidence is linked through the traceability matrix.
- [ ] Existing target capabilities and extension points were searched before proposing new code.

## Design

- [ ] Fit-gap classification is approved.
- [ ] Target layers and dependencies follow the target profile.
- [ ] Target profile and contract/comparer versions are recorded.
- [ ] Migration kernel and source-profile versions are recorded.
- [ ] Compatibility behavior is isolated.
- [ ] Deliberate deviations have decision records and owners.
- [ ] Transaction, concurrency, and idempotency behavior is explicit.
- [ ] Identity, routing, schema, cache, and workload ownership are explicit.
- [ ] Canonical comparison and approved-difference rules are explicit.
- [ ] Reuse, extension, local implementation, and temporary-duplication decisions are documented.
- [ ] Rollback remains technically possible.
- [ ] Committed writes and external side effects have a recovery method.

## Pre-Implementation Testability Gate

- [ ] Highest-risk behaviors and failure modes map to planned tests.
- [ ] A reusable harness and synthetic or approved sanitized fixtures exist before target coding.
- [ ] The harness runs against the legacy capability and records the fixture, environment, commands, results, and limitations.
- [ ] Observed legacy quirks are classified as required compatibility, deliberate change, or unresolved fit-gap.
- [ ] A controlled known-bad result, mutation, fixture, or fault proves the harness can detect regression.
- [ ] Test strategy and baseline receive independent review before target implementation.
- [ ] Any risk that cannot be tested before implementation has compensating controls and explicit acceptance.
- [ ] Specification, test assets, and baseline form a reviewable Git checkpoint.

## Implementation

- [ ] HTTP adapters contain no business or persistence logic.
- [ ] I/O is asynchronous and cancellation-aware.
- [ ] Live shadow behavior cannot duplicate writes or external side effects.
- [ ] SQL is parameterized.
- [ ] Secrets and personal data are not logged.
- [ ] Public contracts use explicit request, response, and error types.
- [ ] Generated code is identified and reviewed according to policy.
- [ ] Architecture validators pass using the recorded target profile.
- [ ] The slice is integrated through the existing target composition and ownership model.
- [ ] Changes are cohesive and reviewable; unrelated cleanup or refactoring is isolated.
- [ ] Appropriate tests and diff review occur at each Git checkpoint.

## Verification

- [ ] Unit tests cover rules and helpers.
- [ ] Integration tests cover persistence and adapters.
- [ ] Contract tests cover status, shape, casing, and serialization.
- [ ] Authentication and authorization parity tests cover allow and deny cases.
- [ ] Differential tests compare old and new behavior over a sanitized corpus.
- [ ] Comparison evidence records sample counts, errors, and approved differences separately.
- [ ] Write tests verify persisted state and restore fixtures.
- [ ] Unexplained mismatches equal zero.
- [ ] Concurrent-write, retry, duplicate, timeout, and dependency-failure scenarios pass.
- [ ] Performance is measured against an agreed baseline.
- [ ] Solution-wide regression tests pass in addition to slice-local tests.
- [ ] Accepted slice tests and defect reproductions are added to the permanent regression suite.
- [ ] Refactoring begins from a recorded green revision and preserves the baseline in small reviewable steps.

## Operations

- [ ] Externally owned CI/CD, infrastructure, hosting, credentials, and environment dependencies identify an owner and service-management request.
- [ ] Expected checks, acceptance evidence, review dates, and current handoff status are recorded.
- [ ] Organization-specific deployment assets are selected through an approved platform profile rather than invented by the migration slice.
- [ ] Configuration and secrets are externalized.
- [ ] Health probes reflect dependency semantics.
- [ ] Structured logs include correlation identifiers.
- [ ] Metrics, traces, alerts, and dashboards are ready.
- [ ] Capacity, timeout, retry, and rate-limit behavior is tested.
- [ ] Route precedence, forwarding, health, failback, and configuration outage are tested.
- [ ] Job, queue, file, webhook, cache, and index ownership is reconciled where applicable.
- [ ] Deployment and rollback procedures are exercised.
- [ ] Data and side-effect recovery procedures are rehearsed.

## Learning and Integration

- [ ] Defects, mismatches, repeated review findings, workarounds, and performance observations are classified.
- [ ] Applicable findings have migration learning records and owners.
- [ ] Generalized lessons change a versioned control or record an approved non-generalization decision.
- [ ] In-flight slices are assessed against new profile and factory versions.
- [ ] Temporary duplication and optimization candidates are assigned to a wave review.

## Publication Safety

- [ ] No internal URLs, hostnames, resource names, accounts, or project codes.
- [ ] No customer documents, proprietary code, screenshots, or real data.
- [ ] No credentials, tokens, certificates, or connection strings.
- [ ] Staged changes pass secret and organization-name scans.
- [ ] Every included artifact has publication permission and compatible licensing.

## Approval

- [ ] Engineering review complete.
- [ ] Security review complete where required.
- [ ] Application owner accepts behavior.
- [ ] Operations accepts deployment and support.
- [ ] Cutover and rollback owners are named.
