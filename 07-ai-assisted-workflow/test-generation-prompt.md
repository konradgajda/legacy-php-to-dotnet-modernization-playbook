# Test Generation Prompt

```text
Create old-vs-new API comparison test cases for the documented endpoint.

Include:
- representative happy paths
- edge cases for null, empty, missing, zero, "0", false, invalid dates, Unicode, auth failures, duplicates, and unexpected enum values
- normalization rules for dynamic fields
- difference classification guidance

Requirements:
- Be conservative.
- Separate facts from assumptions.
- List unknowns.
- Do not invent behavior.
- Preserve legacy behavior unless explicitly changed.
- Flag risky PHP-to-C# semantic differences.
```
