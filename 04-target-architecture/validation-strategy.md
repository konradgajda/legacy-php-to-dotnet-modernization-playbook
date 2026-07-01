# Validation Strategy

## Compatibility-first validation

Validation should be explicit, testable, and compatible with legacy expectations.

## Guidance

- validate inputs at the API boundary
- distinguish malformed requests from legacy-tolerated requests
- avoid framework-default automatic responses if they differ from the legacy contract
- centralize validation rules where they can be reviewed alongside comparison results

## Review questions

- What invalid inputs did the legacy endpoint still accept?
- Did legacy behavior coerce values instead of rejecting them?
- Are validation errors part of a known response format?
