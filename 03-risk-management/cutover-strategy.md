# Cutover Strategy

## Principles

- prefer incremental cutover over all-at-once replacement
- begin with low-risk, read-only paths when possible
- use evidence from comparison runs before full traffic shift
- keep rollback fast and low-friction

## Example staged cutover model

1. internal validation only
2. comparison harness execution against representative traffic
3. limited exposure behind a route switch or feature flag
4. monitored expansion to broader traffic
5. full cutover with rollback readiness

## Cutover readiness questions

- Is comparison evidence sufficient?
- Are accepted differences documented?
- Are undocumented consumers still a material risk?
- Are side effects and transaction behavior understood?
- Is monitoring good enough to detect regressions quickly?
