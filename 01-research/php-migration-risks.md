# PHP Migration Risks

Legacy PHP systems often contain behavior that is technically consistent with the production contract but poorly documented in code or external documentation.

## Common PHP-specific risk areas

- loose typing and coercion in conditional logic
- array-versus-object ambiguity in request or response handling
- silent fallback behavior in missing field scenarios
- stringly typed dates and numbers
- inconsistent null, empty string, and missing-field treatment
- global state or configuration usage
- hidden includes, helpers, or framework conventions
- implicit output shaping via serializer or array construction order

## Research reminders

- inspect runtime behavior, not just code structure
- treat surprising legacy behavior as a contract candidate until disproved
- record unknowns separately from verified facts
