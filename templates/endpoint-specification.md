# Endpoint Migration Specification

- Migration ID:
- Status: Not started / In progress / Shadow / Canary / Cut over / Decommissioned
- Fit-gap: Directly mappable / Adaptation required / Redesign required
- Owner:

## Purpose

Describe what the endpoint does, who calls it, and the business outcome.

## Contract

| Aspect | Legacy | Target |
| --- | --- | --- |
| Method and route | | |
| Authentication | | |
| Request content types | | |
| Success status/body | | |
| Error statuses/bodies | | |
| Relevant headers | | |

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

## Dependencies

| Role | Dependency | Operation | Failure behavior |
| --- | --- | --- | --- |
| Database / File store / External API / Queue | | | |

## Compatibility Decisions

| Behavior | Preserve / Change | Reason | Decision record |
| --- | --- | --- | --- |
| | | | |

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

## Rollout

- Shadow strategy:
- Canary strategy:
- Reconciliation:
- Rollback trigger:
- Rollback action:
- Soak period:
- Decommission criteria:

## Open Questions

| Question | Owner | Due date | Resolution |
| --- | --- | --- | --- |
| | | | |
