# Local Database-First And Integration Workflow

This field workflow turns a database backup, a runnable legacy API, and incremental endpoint work
into reviewable migration evidence. It specializes the pack's
[migration workflow](migration-workflow.md); it does not replace its design and approval gates.

Use only authorized, sanitized data and fixtures. Keep database backups, extracted customer data,
captured payloads, credentials, host names, and private evidence outside this public repository.

## Recommended Sequence

1. Record the slice, source revision, selected profiles, owners, dependencies, and data classification.
2. Obtain an authorized backup or synthetic equivalent, sanitize it, and restore an immutable `T0`
   baseline in an owner-supplied local environment such as Docker on WSL.
3. Run the legacy application locally when feasible. Capture its runtime and dependency versions,
   database settings, and startup commands so another reviewer can reproduce the observations.
4. Analyze the route, middleware, source, database objects, integrations, business decisions, and
   failure paths. Treat source findings as hypotheses until runtime behavior confirms them.
5. Build the incremental LINQPad characterization harness. Capture happy, unhappy, boundary,
   authorization, not-found, conflict, malformed-input, and dependency-failure scenarios.
6. Save the accepted legacy baseline and deliberately change one expected result to prove that the
   comparator detects a known-bad outcome. Preserve the accepted cases as regression controls.
7. Generate a discovery-only database-first ORM snapshot in the authorized analysis directory;
   record and hash its provider, version, command, selected objects, and output. Do not reference it
   from target projects.
8. Compare target designs, resolve or record fit-gaps, and obtain design approval.
9. Scaffold the approved solution, then regenerate only the reviewed tables and views required by
   the current slice into `Infrastructure.Persistence/Generated`; never copy the discovery snapshot.
10. Implement the contract, use case, and adapters. Treat generated EF Core types as persistence
   details; do not expose them as public contracts or use them as the target domain design.
11. Run the target in its local container and compare both HTTP results and database state with the
    legacy baseline. Restore `T0` before each implementation performs a write and again in `finally`.
12. Review each endpoint-sized increment. Review the whole capability or controller when its related
    endpoints are complete, then retain all accepted tests for later slices.
13. After refactoring, rerun the accepted LINQPad suites for the current slice and every previously
    migrated endpoint that the changed code can affect.

The first pilot should be a small representative walking skeleton, not automatically the easiest
GET. After the pilot has exercised the important architecture and operational risks, simple read
endpoints are useful low-risk increments. When behavior spans several controllers, make the
capability the review unit rather than preserving the legacy file boundary.

## Local Database Baseline

Record enough information to reproduce database behavior, including provider and server versions,
collation, character set, SQL mode, time zone, precision, defaults, triggers, views, stored routines,
and transaction assumptions. Multiple physical databases and cross-database behavior must remain
explicit.

Keep the original sanitized restore immutable. Create disposable working copies for probes. For a
write comparison, both implementations must begin from the same snapshot; sequentially exercising
legacy and target against a mutated shared database is not valid parity evidence.

Database-first scaffolding is a discovery and adapter-generation technique, not an architecture
decision. Record the exact provider version and scaffold command, keep generated output separate
from hand-written behavior, and regenerate only within the reviewed slice boundary. A pre-design
snapshot belongs outside target projects; the post-approval model is generated afresh into
`Infrastructure.Persistence/Generated`.

## Evidence When Source Or Documentation Is Missing

| Available evidence | Required approach | Limitation to record |
| --- | --- | --- |
| Source, documentation, and runnable system | Trace the implementation and confirm each relevant path with runtime probes | Unreached paths and environment differences |
| Documentation and runnable system | Treat documentation as a hypothesis and verify observable behavior | Undocumented decisions and side effects |
| Runnable system only | Perform black-box characterization across inputs, identities, data states, and dependency outcomes | Behavior not safely observable or not exercised |
| Source only | Build a provisional contract from static analysis and mark it unaccepted | No runtime parity claim until an authorized baseline exists |

Testing every available row can improve data coverage, but it does not prove branch coverage. Build
an explicit behavior matrix across route and input variants, authentication and authorization,
representative database states, boundary/null/encoding cases, and dependency failures. Record what
was observed, what was not observed, the sampling rule, and the remaining uncertainty. Time limits
reduce confidence; they do not turn an untested assumption into accepted behavior.

## Repeated Full-Dataset Performance Probes

When an authorized, sanitized full database is available, a record-by-record LINQPad pass can reveal
data-dependent performance anomalies that small fixtures miss. Keep the harness rerunnable and make
several measured passes against both legacy and target. Use the same snapshot, container resources,
dependency state, and request concurrency. Declare whether the comparison is warm-cache or cold-cache,
exclude warm-up iterations, and vary or randomize record order so sequence and cache effects are visible.

Record a private case identifier, implementation, pass, duration, outcome, response size, and
correlation/trace ID for each call. Do not copy database keys, payloads, or full-dataset results into
this public repository. Summarize distributions and repeated outliers rather than relying on one slow
request; retain p50, p95, p99, sample count, and the execution environment with the slice evidence.

A record that is consistently slow across passes is a candidate for diagnosis, not automatic proof
that target code should be optimized. Use its correlation ID to inspect database duration and query
plan, query count and N+1 behavior, returned cardinality, serialization and payload size, external-call
time, locks, retries, and cache state. Add a reproducible performance case or benchmark before changing
the implementation, then rerun contract, side-effect, and full-dataset comparisons after the change.

Full-dataset passes complement the behavior matrix: they broaden data-shape and performance sampling,
while explicit happy, unhappy, boundary, identity, and dependency-failure scenarios cover behavior.
For mutating endpoints, use disposable database copies or restore `T0` per isolated case; do not let
one record's write change the inputs or timing of later comparisons.

## Enforced Write State Transition

Every `POST`, `PUT`, `PATCH`, and `DELETE` scenario declares an explicit transition:

```text
independent T0 -> legacy request -> legacy HTTP + legacy T1 + side effects -> verified reset
independent T0 -> target request -> target HTTP + target T1 + side effects -> verified reset
```

Empty `databaseBefore`, `databaseAfter`, or `cleanup` assertions are rejected for mutating endpoints,
including validation and not-found cases where the expected transition is `unchanged`. The parity
command must write the standardized JSON result to `FACTORY_STAGE_RESULT_PATH`. Factory parses it
and requires every executed case to be either an exact match or an owner-approved delta, with zero
unapproved HTTP, database, or side-effect mismatch and zero fixture-restoration failure. An exit code
alone and hand-edited `databaseStateMatched` fields are not sufficient promotion evidence.

## Test Responsibilities

| Test layer | Purpose | Dependency treatment |
| --- | --- | --- |
| Unit | Application outcomes, mapping, validation, cancellation, and policy | Fakes or mocks at capability-specific ports |
| Contract | HTTP binding, status codes, headers, and serialized shapes | Target hosted locally; controlled substitutes where appropriate |
| Integration | EF mappings, queries, transactions, and external adapter semantics | Disposable real database and realistic local services |
| Differential | Legacy versus target responses and side effects from the same baseline | LINQPad harness and sanitized `T0` fixtures |
| Recovery/resilience | Timeout, retry, partial failure, reconciliation, and safe restart | Fault-capable local dependencies or governed environment evidence |

Mocks make unit tests fast and deterministic, but they are not promotion evidence for an integration
adapter. Run at least one adapter-level test against a realistic local implementation of each
important dependency - for example, a disposable SFTP container for an SFTP adapter.

The target logging mechanism provides a second diagnostic angle for the same probes. Emit structured,
bounded events at the owning boundary with outcome, duration, dependency duration, correlation/trace
ID, and safe cardinality indicators. Avoid raw record values and duplicate timing logs across layers.
Measure logging overhead and use traces or metrics for high-volume detail when per-record information
logging would be excessive.

## Cumulative Regression After Refactoring

Accepted LINQPad cases form a cumulative regression suite. Before refactoring, identify the impact
set from project references and shared behavior. After refactoring, run the focused target tests and
the accepted LINQPad suites for every affected current or previously migrated endpoint. Changes to
shared middleware, authorization, serialization, compatibility mapping, dependency injection,
persistence infrastructure, or integration adapters normally require a wider capability or full
migrated-endpoint run.

Compare the target with the existing accepted legacy baseline; do not overwrite that baseline merely
because a refactor produces different output. Any mismatch must be reproduced, classified, and either
fixed or approved as a deliberate contract change. Restore `T0` for mutating scenarios and retain the
regression result as refactoring evidence.

## Transitional File And Object Storage Integrations

A directory on the legacy Linux host may need to become an SFTP-accessible dependency when the target
moves to Kubernetes, while dependent applications are not yet ready for Azure Blob Storage. Keep the
transition behind an application-owned, capability-specific port:

```mermaid
flowchart LR
    Php[Legacy PHP service] --> Directory[Linux host directory]
    UseCase[Target application use case] --> Port[Document capability port]
    Port --> Sftp[Transitional SFTP adapter]
    Port -. approved future stage .-> Blob[Azure Blob adapter]
    Sftp --> Directory
    Blob --> Store[Blob container]
    Root[Composition root] -. injects one approved adapter .-> Port
```

Prefer operations such as `StoreDocument`, `ReadDocument`, or `ListPendingExports` over a generic
filesystem abstraction. A later object-storage adapter may not preserve directory semantics,
listing order, atomic rename, locks, timestamps, or consistency behavior from a shared folder.

For the temporary adapter, test and document path normalization, traversal protection, encoding,
permissions, overwrite behavior, file visibility, ordering, timestamps, partial transfers, atomicity,
timeouts, retries, cancellation, duplicate delivery, and recovery. Define monitoring and
reconciliation for transfers that can fail after only part of the operation completes.

Create separate local-directory, SFTP, and Blob adapter classes only when their stages are required.
Keep provider SDKs, credentials, endpoints, and error translation in Infrastructure.Integrations,
and select the current adapter through dependency injection in CompositionRoot. Reuse a
provider-neutral conformance suite for the promised read/store behavior, then add integration tests
for semantics unique to each provider.

Record the temporary transport as an explicit compatibility or deferred-capability item with a
migration ID, owner, reason, target stage, review date, safeguards, acceptance tests, and removal
criterion. Keep one authoritative writer during coexistence; shadow validation must not duplicate
live file or database side effects.

## Increment Review Checkpoint

Before accepting an endpoint or capability increment, confirm that:

- legacy behavior and uncertainty are documented;
- the accepted harness still detects the controlled known-bad result;
- public contracts do not expose generated persistence entities;
- unit, contract, integration, and differential evidence remain distinct;
- the target container runs against the declared local dependencies;
- database state and external side effects are compared from a controlled baseline;
- all previously accepted LINQPad suites in the refactoring impact set still pass;
- mocks are backed by realistic adapter-level tests where dependency behavior matters;
- each replaceable file adapter passes the same application-port conformance suite;
- temporary compatibility adapters have ownership, monitoring, recovery, and removal criteria; and
- no private data, credentials, or organization-specific evidence has entered the public pack.
