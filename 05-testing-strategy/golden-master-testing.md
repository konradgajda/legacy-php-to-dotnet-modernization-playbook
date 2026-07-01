# Golden Master Testing

Golden master testing captures observed legacy behavior and uses it as the baseline for the replacement implementation.

## Core flow

1. call the old PHP endpoint
2. call the new .NET endpoint with the same logical request
3. normalize expected dynamic fields
4. compare status codes, headers, and response bodies
5. report differences
6. classify differences as accepted differences or defects

## Normalization examples

Normalize only values that are expected to change legitimately, such as:

- generated identifiers
- timestamps
- correlation IDs
- environment-specific links
- ordering differences only if ordering is truly non-contractual

## Guardrail

Do not over-normalize. If too much is normalized, the comparison becomes false comfort.
