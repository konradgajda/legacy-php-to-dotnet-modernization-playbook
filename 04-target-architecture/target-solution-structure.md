# Target Solution Structure

Use a pragmatic ASP.NET Core WebAPI structure that keeps migration work understandable and testable.

## Recommended layers

- **API layer:** Controllers or minimal APIs, request binding, response shaping
- **Application services:** Use-case orchestration and compatibility-focused flow control
- **Domain / business layer:** Business rules that should become explicit and testable
- **Data access layer:** Repository or query abstractions, database interaction, transaction coordination
- **Integration layer:** External HTTP, file, message, or service dependencies
- **Shared cross-cutting:** Validation, logging, auth abstractions, configuration, error translation

## Practical structure goals

- keep endpoint logic thin at the boundary
- isolate mapping and error translation so parity work is explicit
- avoid over-engineering until behavior parity is proven
- favor clarity over premature abstraction
