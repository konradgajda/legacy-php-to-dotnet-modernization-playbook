# Endpoint Documentation Prompt

```text
From the provided PHP source, logs, and sanitized notes, produce an endpoint inventory entry.

Include:
- Endpoint ID
- Legacy route
- Target route
- HTTP method
- Request parameters
- Request body
- Response shape
- Status codes
- Authentication / authorization
- Database tables touched
- External dependencies
- Known consumers
- Side effects
- Risk level
- Test coverage status
- Migration status
- Notes

Requirements:
- Separate facts from assumptions.
- List unknowns explicitly.
- Do not invent behavior.
- Preserve legacy behavior unless explicitly changed.
- Flag risky PHP-to-C# semantic differences.
```
