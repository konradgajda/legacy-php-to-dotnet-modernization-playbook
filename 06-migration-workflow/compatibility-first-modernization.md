# Compatibility-First Modernization

Compatibility-first means the first success condition is behavioral safety.

## In practice

- preserve consumer-visible behavior first
- make internal improvements where they do not increase migration risk
- defer larger cleanup until parity is demonstrated
- treat every surprising legacy behavior as something to verify, not automatically remove

## Anti-patterns

- rewriting based on what the legacy system should have done
- enforcing stricter validation without evidence or approval
- replacing custom error behavior with framework defaults accidentally
