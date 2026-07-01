# PHP Code Analysis Prompt

```text
Analyze the provided PHP file for migration planning.

Tasks:
1. Summarize the endpoint or component responsibilities.
2. List observable inputs, outputs, dependencies, and side effects.
3. Identify likely business rules, validation behavior, and hidden assumptions.
4. Call out PHP-specific semantics that may drift in C#.
5. Separate facts from assumptions.
6. List unknowns that require runtime verification.

Constraints:
- Be conservative.
- Do not invent behavior.
- Preserve legacy behavior unless explicitly changed.
- Flag risky PHP-to-C# semantic differences.
- Keep the output sanitized and use placeholders where needed.
```
