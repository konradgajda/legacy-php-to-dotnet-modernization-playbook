# Risk Review Prompt

```text
Review the documented migration slice and produce a risk summary.

Include:
- behavioral risks
- delivery risks
- hidden dependency risks
- security concerns
- observability gaps
- rollback concerns
- recommended mitigations

Requirements:
- Be conservative.
- Separate facts from assumptions.
- List unknowns.
- Do not invent behavior.
- Preserve legacy behavior unless explicitly changed.
- Flag risky PHP-to-C# semantic differences.
```
