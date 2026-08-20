# Migrating Non-HTTP Workloads

Scheduled jobs, queue consumers, file processors, webhooks, and derived-data pipelines require explicit ownership transfer. Routing HTTP traffic does not migrate them, and running old and new workers together can duplicate side effects.

## Inventory the Workload Contract

For each workload, capture:

- Trigger, schedule, queue or topic, file location, webhook source, and manual invocation path.
- Input schema, ordering, partitioning, deduplication, and replay behavior.
- Reads, writes, external calls, emitted messages, files, emails, and audit records.
- Transaction boundary, retry policy, poison-message handling, timeout, and cancellation.
- Concurrency, lease, lock, leader-election, and overlapping-run behavior.
- Throughput, backlog, age, completion time, retention, and recovery objectives.
- Authentication, authorization, secrets, network access, and data classification.
- Current owner, target owner, migration ID, rollback action, and decommission criterion.

Use runtime evidence to find work that source-code scans miss: operating-system schedulers, control panels, database schedulers, queue subscriptions, object-store notifications, and external webhook registrations.

## Ownership Patterns

| Pattern | Appropriate use | Safety rule |
| --- | --- | --- |
| Passive shadow | New worker validates parsing or decisions without committing side effects | Suppress all writes and external effects |
| Single active owner | One scheduler, consumer group, or lease holder processes production work | Prove old ownership is disabled before enabling new ownership |
| Dual publication | Producers temporarily emit old and new event forms | Use an outbox and reconcile delivery; do not publish independently after commit |
| Replay in isolation | Historical messages or files validate target behavior | Use a separate destination and synthetic or approved sanitized data |
| Partition transfer | Ownership moves by tenant, shard, topic partition, or time range | Make partition assignment mutually exclusive and observable |

Avoid active-active processing unless the business operation is demonstrably idempotent and duplicate execution is tested.

## Queues and Events

- Preserve message keys, ordering guarantees, headers, schema identifiers, and delivery semantics.
- Assume at-least-once delivery unless the complete system proves otherwise.
- Make consumers idempotent using a business key or inbox record where duplicate effects matter.
- Do not attach the target consumer to the legacy consumer group until ownership transfer is intended.
- Define poison-message quarantine, replay authorization, retention, and alerting.
- Version event schemas additively and verify every active consumer before removing fields.
- Reconcile consumed, succeeded, retried, dead-lettered, and emitted-message counts.

## Scheduled Jobs

- Record time zone, daylight-saving behavior, missed-run handling, and overlap policy.
- Use one scheduling authority during cutover.
- Add a distributed lease when more than one target instance could run the job.
- Parameterize a bounded business interval so a failed run can be replayed safely.
- Emit a run ID, migration ID, input range, result counts, and completion status.
- Test restart after partial completion and verify that retry does not duplicate effects.

## Files, Storage, and Webhooks

- Treat file name, path, encoding, delimiter, compression, atomic-write, and retention rules as contracts.
- Use quarantine and checksum validation before processing untrusted files.
- Prevent both systems from claiming or deleting the same file.
- Preserve webhook signature validation, replay windows, response deadlines, and retry behavior.
- Change external webhook registrations only with a tested reversal procedure.
- Reconcile object counts, checksums, emitted callbacks, and downstream acknowledgements.

## Caches, Search, and Derived Data

Document cache and index ownership separately from the source database. Version keys and serialization when PHP and .NET cannot share them. During transfer, rebuild derived data from an authoritative source, compare counts and representative queries, and retain a repeatable rebuild process rather than attempting manual repair.

## Migration Sequence

1. Capture the workload contract and baseline throughput, backlog, failures, and completion time.
2. Build deterministic tests with synthetic messages, schedules, and files.
3. Run passive shadow or isolated replay with side effects suppressed.
4. Drain or mark the ownership boundary and record the final legacy checkpoint.
5. Disable legacy ownership and verify it is inactive.
6. Enable target ownership from the agreed checkpoint.
7. Reconcile inputs, outputs, side effects, backlog, and downstream acknowledgements.
8. Keep rollback possible until retention and replay windows close.

## Exit Criteria

- [ ] Every non-HTTP trigger and side effect has an owner and migration ID.
- [ ] Duplicate execution, ordering, retry, poison, and replay behavior are tested.
- [ ] Ownership transfer is mutually exclusive and auditable.
- [ ] Backlog, throughput, age, and failure alerts are active.
- [ ] Reconciliation shows no unexplained loss or duplication.
- [ ] Legacy schedules, subscriptions, credentials, and registrations are removed after soak.
