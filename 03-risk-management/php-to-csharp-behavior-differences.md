# PHP-to-C# Behavior Differences

## High-attention differences

| Topic | PHP tendency | C# / ASP.NET Core tendency | Migration concern |
|---|---|---|---|
| Typing | Loose coercion | Explicit typing | Branches may change silently |
| Truthiness | `false`, `0`, `"0"`, `""`, `null`, and empty arrays can be treated similarly in conditions | Distinct boolean and conversion rules | Request validation and business rules may diverge |
| Missing vs null | Often mixed in arrays / request handling | More explicit binding outcomes | Contract drift in payload handling |
| Arrays | Can represent lists or maps fluidly | Separate list/dictionary models | Serialization and ordering issues |
| Dates | Often string-based and runtime-locale influenced | Structured parsing APIs | Offset/default timezone differences |
| Numbers | Dynamic numeric casting | Explicit integral/decimal types | Precision and overflow differences |
| Errors | Custom mixed patterns | Framework conventions | Error envelopes and status codes change |
| Serialization | Ad hoc array shaping | Serializer policy-driven output | Naming, null handling, enums, and order may shift |

## Working rule

For every migrated endpoint, list the specific language/runtime differences that matter for that endpoint rather than relying only on generic guidance.
