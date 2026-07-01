# Unknowns and Assumptions

Keep unknowns separate from facts.

| ID | Type | Statement | Basis | Risk if wrong | Owner | Target date | Status |
|---|---|---|---|---|---|---|---|
| U-001 | Unknown | ExampleEndpoint may be used by a scheduled integration | Partial log evidence | High |  |  | Open |
| A-001 | Assumption | LegacyApi uses server-local timezone when date input omits offset | Code review only | High |  |  | Open |

## Working rule

- facts come from observed runtime behavior, trusted documentation, or confirmed implementation evidence
- assumptions must be tested or explicitly accepted
- unknowns must be owned
