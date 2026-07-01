# Endpoint-by-Endpoint Workflow

Use this workflow for each endpoint or small endpoint group.

1. **Discover** the real inputs, outputs, dependencies, and consumers.
2. **Document** the endpoint using the inventory templates.
3. **Capture legacy behavior** with runtime evidence and focused analysis.
4. **Design target behavior** with compatibility-first rules.
5. **Implement** the ASP.NET Core replacement slice.
6. **Compare** old and new behavior using the comparison harness.
7. **Review** semantic drift, risks, and accepted differences.
8. **Deploy behind a controlled route or feature flag**.
9. **Monitor** logs, metrics, and consumer feedback.
10. **Mark migrated** only after evidence supports parity or approved exceptions.

## Rule

Do not skip discovery because implementation feels straightforward. Straightforward code can still hide contract-critical behavior.
