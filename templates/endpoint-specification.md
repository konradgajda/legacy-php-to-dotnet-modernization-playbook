# Endpoint Migration Specification

- Migration ID:
- Status: Not started / In progress / Shadow / Canary / Cut over / Decommissioned
- Fit-gap: Directly mappable / Adaptation required / Redesign required
- Owner:
- Migration kernel/version:
- Source profile/version:
- Target profile/version:
- Contract/comparer version:

## Purpose

Describe what the endpoint does, who calls it, and the business outcome.

## Contract

| Aspect | Legacy | Target |
| --- | --- | --- |
| Method and route | | |
| Authentication | | |
| Authorization | | |
| Request content types | | |
| Success status/body | | |
| Error statuses/bodies | | |
| Relevant headers | | |
| Caching/rate limits | | |

## Request Fields

| Source | Name | Type | Required | Validation | Notes |
| --- | --- | --- | --- | --- | --- |
| Route / Query / Header / Body | | | | | |

## Response Fields

| JSON path | Type | Nullable | Source | Transformation | Notes |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

Use synthetic examples only.

## Behavior

### Processing Flow

1. Validate transport input.
2. Resolve required entities.
3. Apply business rules in observed order.
4. Read or persist data.
5. Shape the response.

### Business Rules

| ID | Rule | Failure behavior | Evidence |
| --- | --- | --- | --- |
| | | | |

### Side Effects

| Side effect | Transaction boundary | Idempotency | Compensation/rollback |
| --- | --- | --- | --- |
| | | | |

### Data and Concurrency

| Concern | Legacy behavior | Target decision | Test/evidence |
| --- | --- | --- | --- |
| Authoritative writer | | | |
| Isolation and locking | | | |
| Optimistic concurrency | | | |
| Deadlock/retry behavior | | | |
| Audit or migration marker | | | |
| Cache/index invalidation | | | |

## Dependencies

| Role | Dependency | Operation | Failure behavior |
| --- | --- | --- | --- |
| Database / File store / External API / Queue | | | |

## Compatibility Decisions

| Behavior | Preserve / Change | Reason | Decision record |
| --- | --- | --- | --- |
| | | | |

## Canonical Comparison

- Eligible methods/statuses/cohorts:
- Required and ignored headers:
- Array ordering/key rules:
- Null, missing, empty, timestamp, and numeric rules:
- Sensitive-field redaction:
- Approved difference IDs:
- Minimum sample count and observation window:
- Maximum unapproved differences and comparison errors:

## Pre-Implementation Testability Gate

- Starting revision:
- Test-assets revision:
- Harness location and command:
- Fixture/corpus version and provenance:
- Legacy baseline environment and result:
- Oracle or canonical comparer version:
- Controlled known-bad case and observed failure:
- Untested risks and compensating controls:
- Test-strategy reviewer and decision:
- Legacy quirks preserved, deliberately changed, or unresolved:

Do not begin target implementation until the harness can exercise the highest-risk behavior against the legacy baseline and has demonstrated that it detects a controlled wrong result. Newly discovered defects require a reproducing test before the fix. Accepted tests remain in the regression suite for later refactoring.

## Target Mapping

| Layer | Target artifact | Responsibility |
| --- | --- | --- |
| HTTP | | Binding and response translation |
| Application | | Orchestration and validation |
| Domain | | Invariants and business rules |
| Persistence | | Parameterized data access |
| Contracts | | Request, response, and error types |
| Compatibility | | Temporary legacy shaping |

## Test Plan

| Test | Category | Expected evidence |
| --- | --- | --- |
| Happy path | Unit / Integration / Contract / Differential | |
| Each business failure | | |
| Malformed input | | |
| Dependency failure | | |
| Write-state verification | | |
| Concurrency/idempotency | | |
| Authorization allow/deny matrix | | |
| Canonical response comparison | | |
| Routing timeout/failure | | |
| Recovery/reconciliation rehearsal | | |

## Rollout

- Shadow strategy:
- Canary strategy:
- Canary cohort key and stickiness:
- Authoritative writer:
- Routing/failback control:
- Reconciliation:
- Rollback trigger:
- Rollback action:
- Data/side-effect recovery procedure:
- Soak period:
- Decommission criteria:

## Traceability

| Behavior/rule ID | Legacy evidence | Target artifact | Test evidence | Rollout evidence |
| --- | --- | --- | --- | --- |
| | | | | |

## Open Questions

| Question | Owner | Due date | Resolution |
| --- | --- | --- | --- |
| | | | |
