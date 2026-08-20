# Data and Schema Coexistence

When PHP and .NET share data, the database contract is a production API. Both runtimes must agree on schema, transaction, concurrency, database-object, and cache behavior throughout coexistence.

## Choose the Data Strategy

| Strategy | Use when | Main constraint |
| --- | --- | --- |
| Shared database and schema | Incremental endpoint migration needs immediate consistency | Every change must remain compatible with all active readers and writers |
| Shared database with owned tables or schema | New capabilities can have explicit ownership boundaries | Cross-boundary transactions and foreign keys need deliberate handling |
| Separate stores with synchronization | Independent scaling or technology migration is required | Consistency, ordering, replay, reconciliation, and recovery become first-class work |

Avoid changing application architecture and database technology in the same migration slice unless there is no viable alternative and the additional risk is explicitly accepted.

## Establish Ownership and Invariants

For each table, view, stored procedure, trigger, sequence, job, and cache, record:

- Current readers and writers.
- Business invariants and transaction boundaries.
- Database defaults, generated values, collation, time-zone, precision, and null semantics.
- Trigger, audit, cascade, and side-effect behavior.
- Locking, isolation, deadlock, and retry behavior.
- Backup, restore, retention, encryption, and access controls.
- Owning migration ID and decommission condition.

Do not infer the database contract only from ORM models. Inspect schema metadata, database code, query logs, and representative production plans through approved internal processes.

## Expand, Migrate, Contract

1. **Expand**: add nullable columns, compatible defaults, new tables, or parallel indexes without breaking active code.
2. **Backfill**: run restartable, observable batches; throttle load; reconcile counts and checksums.
3. **Dual-read only when necessary**: compare old and new representations without making both authoritative.
4. **Move writes**: assign one authoritative writer per operation and preserve idempotency.
5. **Move reads**: verify correctness and query plans under representative load.
6. **Contract**: remove legacy columns, triggers, procedures, or compatibility mappings only after all consumers and rollback windows are closed.

Forward and rollback application versions must tolerate every schema version available during deployment. A destructive schema rollback is rarely the first recovery option; prefer forward-compatible correction.

## Concurrency and Transactions

- Record the isolation level and locking behavior used by PHP before choosing EF Core defaults.
- Use optimistic concurrency tokens only when every writer preserves and checks them.
- Define handling for `DbUpdateConcurrencyException`, deadlocks, duplicate delivery, and lost connections.
- Keep application transaction boundaries explicit; a repository method per table must not accidentally commit half a business operation.
- Require idempotency keys or deduplication for retried writes where duplicate execution is possible.
- Test PHP and .NET modifying the same records concurrently, including stale updates and lock-order reversal.
- Treat database and message publication as one consistency problem; use an outbox or another approved pattern when atomic cross-system publication is required.

## Select the Data-Access Mechanism by Fit

| Mechanism | Appropriate use |
| --- | --- |
| EF Core LINQ | Aggregate-oriented reads and writes that map clearly and produce acceptable SQL |
| Parameterized SQL or Dapper | Performance-sensitive projections, complex reporting, or controlled legacy-query preservation |
| Existing stored procedure | Database-owned behavior that cannot safely move in the current slice |
| New stored procedure | Only when the target profile explicitly permits database-owned logic |

Capture generated SQL and query plans for critical paths. Avoid `FromSqlRaw` with concatenated input; use parameterized APIs. Preserve views, procedures, and triggers until their behavior has an explicit replacement and parity evidence.

## Migration and Deployment Control

- One pipeline and one owner apply schema changes; application startup must not mutate production schema implicitly.
- Separate schema deployment, backfill, application rollout, and contraction into observable steps.
- Make migrations idempotent or record exactly-once application state in a schema history table.
- Define lock-time limits, online-index strategy, maintenance windows, and abort criteria.
- Verify restore procedures and recovery time before the first production write moves.
- Tag or audit target writes by migration ID where this can be done without changing business semantics.

## Caches and Derived Data

Document cache keys, serialization, TTLs, invalidation ownership, and versioning across both runtimes. During coexistence, either share a compatible cache contract or use versioned namespaces and invalidate both representations after writes. Apply the same ownership rules to search indexes, materialized views, reports, and analytics feeds.

## Exit Criteria

- [ ] Readers, writers, invariants, database objects, and caches are inventoried.
- [ ] Expand, backfill, move, reconcile, and contract steps are approved.
- [ ] Concurrent-write and transaction-failure tests pass.
- [ ] Query plans and capacity are acceptable under dual-system load.
- [ ] Schema and data recovery have been rehearsed.
- [ ] Every destructive change waits until rollback and consumer evidence permits it.

Use [Incident and Data Recovery](06a-incident-and-data-recovery.md) for containment and correction procedures.
