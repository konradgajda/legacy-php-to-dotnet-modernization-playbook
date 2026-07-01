# Test Data Strategy

## Principles

- use sanitized, representative test cases
- favor deterministic data where possible
- include edge cases that reveal semantic differences
- separate stable fixtures from environment-generated values

## Data categories

- typical valid requests
- boundary values
- malformed requests
- legacy-quirk requests that should still be supported
- auth failure scenarios
- duplicate or replayed requests
