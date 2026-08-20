# Non-HTTP Workload Specification

- Migration ID:
- Workload name:
- Type: Schedule / Queue consumer / Queue producer / File / Webhook / Cache / Search / Other
- Status: Not started / Passive shadow / Ready / Cut over / Soak / Decommissioned
- Owner:
- Migration kernel/version:
- Source profile/version:
- Target profile/version:

## Trigger and Ownership

| Aspect | Legacy | Target |
| --- | --- | --- |
| Trigger, schedule, subscription, or registration | | |
| Time zone or partition assignment | | |
| Active-owner or lease mechanism | | |
| Start checkpoint | | |
| Disable and rollback control | | |

## Input Contract

| Input | Schema/version | Ordering | Deduplication key | Retention/replay |
| --- | --- | --- | --- | --- |
| | | | | |

## Processing and Side Effects

| Step | Rule | Transaction boundary | Side effect | Failure/compensation |
| --- | --- | --- | --- | --- |
| | | | | |

## Delivery and Concurrency

- Delivery guarantee:
- Maximum concurrency:
- Lock, lease, or leader election:
- Retry and backoff:
- Timeout and cancellation:
- Poison-message or quarantine behavior:
- Idempotency behavior:
- Partial-completion recovery:

## Security and Data

- Authentication and authorization:
- Secret source and rotation owner:
- Data classification:
- Logging and redaction rules:
- Network and storage boundaries:

## Baseline and Capacity

| Measure | Legacy baseline | Target requirement | Evidence |
| --- | ---: | ---: | --- |
| Throughput | | | |
| Backlog or input age | | | |
| Completion time | | | |
| Failure and retry rate | | | |
| Resource use | | | |

## Test and Reconciliation Plan

| Scenario | Expected result | Evidence |
| --- | --- | --- |
| Passive shadow or isolated replay | | |
| Duplicate delivery | | |
| Out-of-order delivery | | |
| Partial failure and restart | | |
| Poison input | | |
| Dependency outage | | |
| Ownership transfer | | |
| Input/output/side-effect reconciliation | | |

## Cutover and Recovery

- Legacy disable step:
- Target enable step:
- Ownership verification:
- Rollback trigger and action:
- Data or side-effect recovery:
- Soak period:
- Legacy credential, schedule, subscription, or registration removal:

## Open Questions

| Question | Owner | Due date | Resolution |
| --- | --- | --- | --- |
| | | | |
