# Authentication and Authorization

## Principles

- document the legacy auth behavior per endpoint before replacing it
- preserve externally visible auth outcomes during first-phase migration
- centralize authorization decisions where possible, but do not break compatibility to do so

## Questions to answer

- What credentials or tokens are expected?
- What happens when authentication is missing, invalid, or expired?
- Are authorization failures differentiated from authentication failures?
- Do some consumers depend on legacy quirks or fallback behavior?
