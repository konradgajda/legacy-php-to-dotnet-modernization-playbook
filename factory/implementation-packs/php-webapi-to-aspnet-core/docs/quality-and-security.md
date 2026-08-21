# Quality, Security, And Performance Gates

The factory targets production-grade modernization, not merely behavioral equivalence. Parity is
necessary but does not excuse unsafe, inefficient, or difficult-to-maintain target code.

## Development Loop

LINQPad harnesses are executable specifications and retained regression assets:

1. Write happy and unhappy scenarios while characterizing the PHP endpoint.
2. Prove the comparator rejects a controlled known-bad observation.
3. Capture and accept the legacy baseline.
4. Implement the smallest target behavior.
5. Run focused unit/contract/integration tests and the relevant LINQPad cases during development.
6. Refactor only from green tests, then rerun parity and database-state verification for the current
   endpoint and all previously accepted endpoint suites in the refactoring impact set.
7. Add every discovered mismatch as a permanent regression case before fixing it.
8. When sanitized full-dataset access is authorized, repeat record-level passes to identify stable
   data-dependent latency outliers and connect each candidate to target diagnostics.

The harness is not a substitute for target tests. LINQPad verifies externally observable behavior;
unit, architecture, contract, integration, security, and performance tests protect target design.
Changes to shared middleware, authorization, serialization, compatibility, persistence, or integration
code require a broader retained LINQPad run than a change isolated to one use case.

## Design And Staged Capability Gate

Quality begins before code. The design gate requires reviewed legacy analysis, a proven test
strategy, compared architecture options, a phased implementation plan, and an observability plan.
The target profile is selected only after this evidence exists.

An intentional gap may remain in an early one-to-one stage only through an approved deferred
capability record. It must identify the reason, owner, target stage, review date, safeguards,
monitoring, and acceptance criteria. Deferring extra identity support can be valid when the first
stage preserves an existing gateway boundary; leaving it implicit is not valid.

## Logging And Diagnostic Verbosity

Use structured `ILogger<T>` events with stable event names or IDs, correlation/trace identifiers,
bounded dimensions, and explicit severity. `Information` records meaningful lifecycle and outcome
signals, `Warning` records anomalous but handled behavior requiring attention, and `Error` records
failed operations. Avoid duplicate logging at every layer.

Per-category diagnostic verbosity must be configurable without rebuilding the application.
`Debug` or `Trace` activation is narrow, approved, audited, time-bound, and automatically restored.
It never enables credentials, tokens, full bodies, PII, or unbounded values. Controlled scenarios
must prove warning/error events, correlation, redaction, metrics, and alert routing before release.

## Default Promotion Thresholds

Each slice owns `quality-budget.json`. Defaults are strict and can only be changed through an ADR:

- At least 90% line and 90% branch coverage on hand-written, testable new code.
- Zero unapproved parity mismatches.
- Zero new Sonar bugs, vulnerabilities, blocker issues, or critical issues.
- Sonar quality gate passed and every new security hotspot reviewed.
- Zero detected committed secrets and zero high/critical dependency vulnerabilities.
- No unexplained warning in a warnings-as-errors release build.
- Target p95 latency no more than 10% slower than the accepted legacy or target baseline.
- Target allocated bytes per operation no more than 10% above the accepted baseline.
- At least 30 measured samples after warmup for latency/allocation comparison.

Coverage exclusions are narrow, listed, and justified. Generated EF models, generated migrations,
and pure composition may be excluded; business branches, mappings, validators, compatibility code,
and repositories are not excluded merely to satisfy a number. High coverage with weak assertions
does not pass review.

## Enterprise Delivery Ownership

These thresholds describe required solution evidence, not a mandate that the migration team build
the enterprise pipeline or infrastructure. A platform, DevOps, security, or operations team may own
CI/CD, hosting, environment access, and production controls. In that case, the slice records:

- The external owner and service-management request or decision reference.
- The exact build, test, scan, deployment, rollback, and evidence expectations requested.
- Which checks can be run locally while enterprise automation is pending.
- The target environment and acceptance evidence supplied by the owning team.
- Any time-bounded risk acceptance when a required enterprise control is not yet available.

Do not add generic Azure Web Apps, Kubernetes, or other infrastructure merely to make this pack look
complete. Select deployment guidance through an organization-approved platform profile. Keep the
current engineering focus on the migrated solution while unresolved delivery dependencies remain
visible and owned.

## Performance And Memory

Measure before optimizing. Capture query count, SQL duration, endpoint p50/p95/p99, throughput,
allocated bytes, Gen0/Gen1/Gen2 collections where relevant, payload size, and external-call time.
Use BenchmarkDotNet for stable in-process hot paths and repeatable endpoint/load tooling for HTTP
flows. Benchmark Release builds without a debugger and record environment details.

For record-level differential probes, run warm-up plus multiple measured passes under equivalent
resource limits and dependency conditions. Declare cache state and concurrency, vary record order,
and compare distributions rather than single timings. A repeatedly slow record is a diagnostic
candidate. Correlate it with structured logs, traces, query timings/plans, result cardinality,
serialization cost, external calls, locks, retries, and payload size before choosing an optimization.
Keep full-dataset evidence private and sanitized; publish only aggregate, organization-neutral lessons.

Reject common migration inefficiencies unless evidence justifies them:

- Loading full EF entities for read-only projections.
- Tracking read queries.
- N+1 queries or client-side filtering.
- Re-reading after a write without database-generated response state.
- Buffering large bodies/files when streaming is possible.
- Repeated serialization, reflection, or large intermediate collections in hot paths.
- Synchronous I/O, missing cancellation, or unbounded concurrency.

Optimization must preserve contract and side-effect parity. Add a regression test or benchmark
before changing an established behavior for performance.

## Security

Threat-model each slice at its trust boundaries. Verify authentication, authorization, object-level
access, input validation, mass assignment, injection, path/file handling, SSRF, deserialization,
secret handling, sensitive logging, error disclosure, rate limits, dependency vulnerabilities,
and least-privilege database access as applicable.

Never copy a legacy vulnerability silently. Record it as a security decision, preserve only with
explicit risk acceptance, and prefer a versioned or approved correction. Security tests and Sonar
hotspot review are evidence, not optional cleanup after parity.

## Sonar And Repository Checkpoint

Before pushing an endpoint implementation:

1. Run strict restore/build, tests, architecture validation, and coverage.
2. Run dependency vulnerability and secret scanning.
3. Run the complete endpoint LINQPad regression and database-state comparison.
   For refactoring, include every previously migrated endpoint in the recorded impact set.
4. Run performance/allocation checks against the recorded budget.
5. Push the cohesive endpoint slice.
6. Review Sonar new-code results; resolve findings or record an approved, time-bounded exception.
7. Update the slice evidence manifest with report links and exact revisions.

Do not weaken analyzers, exclusions, thresholds, or quality profiles to make a gate green.
