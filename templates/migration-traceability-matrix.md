# Migration Traceability Matrix

- Application migration ID:
- Migration kernel/version:
- Source profile/version:
- Target profile/version:
- Evidence repository or system of record:
- Owner:
- Last reviewed:

Keep customer evidence in an organization-owned repository. This public template records the required relationships, not real customer references.

## Behavior Traceability

| Behavior ID | Legacy evidence | Specification section | Target artifact | Test evidence | Status | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | Discovered / Specified / Implemented / Verified / Retired | |

## Interface and Workload Traceability

| Migration ID | Type | Source route/trigger | Target route/trigger | Contract version | Rollout evidence | Decommission evidence |
| --- | --- | --- | --- | --- | --- | --- |
| | HTTP / Job / Queue / File / Webhook / Other | | | | | |

## Data and Side-Effect Traceability

| Migration ID | Store/object/integration | Legacy reader/writer | Target reader/writer | Invariant or side effect | Reconciliation evidence | Recovery procedure |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |

## Decision and Deviation Traceability

| Decision ID | Migration ID | Target-profile rule | Decision or approved deviation | Approval | Test | Expiry/removal criterion |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |

## Release Gate Traceability

| Migration ID | Discovery | Architecture | Build | Contract/parity | Security | Operations | Cutover | Decommission |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | Evidence link/status | | | | | | | |

## Learning and Factory Feedback

| Learning ID | Triggering evidence | Root-cause category | Generalization scope | Control changed/version | Validation | In-flight impact | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | Slice / Application / Source profile / Target profile / Kernel | | | | |

## Completeness Checks

- [ ] Every observed behavior has a specification owner or an explicit retirement decision.
- [ ] Every specification rule maps to target code and at least one test.
- [ ] Every data write and external side effect maps to reconciliation and recovery evidence.
- [ ] Every approved deviation has an owner and removal criterion.
- [ ] Every cut-over artifact maps back to the target profile and migration ID.
- [ ] Every generalized lesson maps to a versioned control change and validation evidence.
- [ ] In-flight slices have been assessed against applicable profile and control changes.
- [ ] Decommission evidence proves callers, credentials, schedules, routes, and rollback windows are closed.