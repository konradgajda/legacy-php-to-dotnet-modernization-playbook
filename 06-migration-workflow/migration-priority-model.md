# Migration Priority Model

## Recommended order

1. start with low-risk read-only endpoints
2. then complex reads
3. then writes
4. then transaction-heavy or side-effect-heavy endpoints
5. keep high-risk endpoints until behavior is well understood

## Prioritization criteria

- business criticality
- number of consumers
- hidden dependency density
- write and side-effect complexity
- observability readiness
- comparison test feasibility

## Goal

Build confidence and reusable patterns before taking on the riskiest behavior.
