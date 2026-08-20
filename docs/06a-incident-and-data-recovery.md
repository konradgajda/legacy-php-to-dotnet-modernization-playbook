# Incident and Data Recovery

Traffic rollback stops additional target requests. It does not undo writes, emitted messages, files, emails, or calls already completed by the target. Prepare and rehearse data recovery separately from route rollback.

## Preconditions

Before the first canary write, establish:

- Incident commander, routing operator, data-recovery owner, application owner, security contact, and communications owner.
- Endpoint-specific warning, rollback, and data-integrity triggers.
- Access-controlled routing override with known propagation time.
- Migration IDs, audit fields, event IDs, or another method to scope target effects.
- Point-in-time recovery capability with measured recovery point and recovery time.
- Reconciliation queries and dry-run corrective procedures.
- Protected evidence location, communication channels, and escalation contacts.

Do not claim a rollback time objective until the team has rehearsed the complete detection, authorization, route change, propagation, and verification path.

## Response Sequence

### 1. Detect and Declare

Record detection time, affected migration IDs, symptoms, current traffic allocation, suspected data scope, and incident severity. Freeze unrelated migration changes and assign one incident commander.

### 2. Contain

1. Stop or reduce target traffic using the approved routing control.
2. Disable target workers, schedules, or consumers that can extend the incident.
3. Preserve logs, traces, comparison evidence, queue offsets, deployment versions, and configuration history.
4. Block destructive cleanup until the affected scope is understood.
5. Notify downstream owners when messages, files, webhooks, or external calls may be affected.

Prefer the proven legacy route only if it remains compatible with current schema and data. A route rollback can make the incident worse after irreversible ownership or schema changes.

### 3. Determine Scope

Use auditable evidence to identify:

- First and last potentially affected time, accounting for clock skew.
- Target deployment, route cohort, tenant or partition, and migration ID.
- Database rows inserted, updated, or deleted.
- Messages consumed, emitted, retried, or dead-lettered.
- Files created, changed, moved, or deleted.
- External calls, notifications, payments, or emails already completed.
- Cache, search, report, and analytics representations needing rebuild.

Do not rely on timestamps alone when concurrent PHP writes are possible. Combine route assignment, audit history, correlation, deployment, and business identifiers.

### 4. Select a Recovery Method

| Method | Use when | Main caution |
| --- | --- | --- |
| Forward correction | A bounded deterministic fix can restore invariants | Preserve valid concurrent changes |
| Compensating business operation | An external or domain effect has an approved reversal | Compensation may not recreate the original state exactly |
| Point-in-time restore to a side database | Correct state must be reconstructed selectively | Do not overwrite unrelated valid writes |
| Full point-in-time restore | The whole store is compromised and business approves data loss after the recovery point | High blast radius and downtime |
| Rebuild derived data | Cache, search, or reports can be regenerated from an authoritative source | Confirm the source is itself correct |

Database restoration is not a substitute for compensating external side effects.

### 5. Execute Correction

Corrective tooling must:

- Be reviewed by the data and application owners.
- Support dry-run output with affected identifiers and counts.
- Be idempotent or record completed actions.
- Use bounded batches, transactions appropriate to the operation, and cancellation.
- Preserve unrelated concurrent changes and audit the before/after state.
- Stop on unexpected counts, invariant failures, or dependency errors.
- Produce reconciliation evidence without exposing sensitive values.

Take the approved backup or snapshot before correction when feasible. Never improvise unreviewed production SQL during an incident when a rehearsed procedure can be used.

### 6. Verify and Restore Service

Verify business invariants, row and event counts, representative records, downstream acknowledgements, contract tests, and reconciliation totals. Re-enable service in controlled stages, monitor the original trigger plus recovery-specific metrics, and keep the incident open through the agreed observation window.

## Communications

Each update should state known impact, unknowns, containment status, data risk, next decision time, and owner. Avoid unsupported assurance. Follow organizational privacy, security, legal, regulatory, and customer-notification processes when protected data or external effects are involved.

## Rehearsal

Run at least one exercise per critical migration profile that includes:

- Failed target destination and routing rollback.
- Corrupt target write mixed with valid legacy writes.
- Duplicate or missing message.
- Configuration service outage.
- Restore to a side database and selective reconstruction.
- Corrective-script dry run, approval, execution, and verification.

Measure detection, decision, containment, scoping, correction, and verification separately. Feed every gap back into profiles, templates, alerts, and automation.

## Closure Criteria

- [ ] Traffic and workload ownership are stable.
- [ ] Data and external effects are reconciled with zero unexplained differences.
- [ ] Security, privacy, legal, and business notifications are complete where required.
- [ ] Temporary access and incident artifacts follow retention policy.
- [ ] Root cause and control failures have owners and due dates.
- [ ] The failed migration cannot resume until corrective validation passes.