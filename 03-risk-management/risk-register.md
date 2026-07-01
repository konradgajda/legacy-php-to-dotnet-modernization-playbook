# Risk Register

Use this register for migration-specific behavioral and delivery risks.

| Risk | Description | Probability | Impact | Detection method | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|
| Loose typing differences | PHP coercion may not match explicit C# typing paths | High | High | Comparison tests, targeted edge cases, code review | Make coercion rules explicit in mapping and validation |  | Open |
| Null vs empty string behavior | LegacyApi may treat `null`, `""`, and missing values differently | High | High | Response comparison, request replay, edge-case matrix | Preserve observed behavior per endpoint; normalize intentionally only with approval |  | Open |
| false / 0 / "0" behavior | Truthiness differences may change branching logic | High | High | Focused tests for falsy permutations | Add explicit parsing and comparison rules |  | Open |
| Date / timezone differences | Runtime defaults or timezone handling may shift results | Medium | High | Comparison tests with offset/no-offset inputs | Centralize time parsing and timezone assumptions |  | Open |
| JSON serialization differences | Field names, null omission, enum format, or casing may drift | High | High | Body diffing in comparison harness | Lock serializer settings and DTO shapes |  | Open |
| Numeric precision | Decimal or large integer handling may differ | Medium | High | Edge-case payloads and database round-trip tests | Use explicit numeric types and invariant formatting |  | Open |
| SQL differences | Query semantics or parameter behavior may change | Medium | High | Result comparison and query review | Keep queries simple first; validate ordering and null handling |  | Open |
| Hidden business rules | Rules embedded in legacy helpers or conditionals may be missed | High | Critical | PHP analysis, behavior capture, SME review | Inventory rules before refactoring |  | Open |
| Undocumented consumers | Unknown clients may rely on current behavior | High | Critical | Access logs, consumer inventory, rollout monitoring | Start with low-risk endpoints and controlled rollout |  | Open |
| Authentication differences | ASP.NET middleware behavior may reject requests differently | Medium | High | Auth scenario comparison | Match legacy auth responses intentionally |  | Open |
| File encoding | Legacy data or files may rely on encoding assumptions | Medium | Medium | Special-character tests and sample payload review | Standardize encoding boundaries and verify Unicode cases |  | Open |
| Error response differences | New error envelope may differ from legacy payloads | High | High | Negative-path comparison tests | Add response mapping abstraction for legacy-compatible errors |  | Open |
| HTTP status code differences | Framework defaults may change 200/400/401/404/500 semantics | High | High | Status comparison across representative failures | Override defaults where necessary for parity |  | Open |
| Side effects | Writes, notifications, or audit actions may be duplicated or omitted | Medium | Critical | Runbook review, dependency tracing, dual-run observation | Isolate side effects and gate rollout carefully |  | Open |
| Concurrency | Concurrent requests may expose race conditions not seen in legacy flow | Medium | High | Load and duplicate-request scenarios | Review idempotency and locking requirements |  | Open |
| Transactions | Transaction scope changes may alter consistency guarantees | Medium | High | Data integrity tests and failure injection | Keep transaction boundaries explicit and minimal |  | Open |
| Caching | Cache keys, TTLs, or invalidation may drift | Medium | Medium | Response discrepancy analysis and observability | Document cache dependencies before optimization |  | Open |
| Logging gaps | Missing telemetry can delay rollback or root cause analysis | Medium | High | Observability readiness review | Add structured logs and correlation before cutover |  | Open |
