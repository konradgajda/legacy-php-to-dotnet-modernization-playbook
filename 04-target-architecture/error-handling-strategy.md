# Error Handling Strategy

## Goal

Produce predictable, legacy-compatible error responses without leaking internal implementation details.

## Recommended approach

- translate exceptions and validation failures through a dedicated abstraction
- keep a catalog of expected error cases per endpoint
- preserve response shape and status code behavior where required for compatibility
- log enough context for diagnosis without exposing sensitive data

## Caution

ASP.NET Core defaults may not match legacy behavior. Treat framework defaults as implementation details, not contract truth.
