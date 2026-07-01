# Code Review Prompt

```text
Review the proposed ASP.NET Core migration changes for semantic drift risk.

Focus on:
- behavior changes versus LegacyApi
- request binding differences
- null/empty/missing value handling
- status code and error payload differences
- serializer differences
- auth and side-effect differences
- logging and rollback readiness

Requirements:
- Be conservative.
- Separate facts from assumptions.
- List unknowns.
- Do not invent behavior.
- Preserve legacy behavior unless explicitly changed.
- Flag risky PHP-to-C# semantic differences.
```
