# Evidence-Led ASP.NET Core Architecture

## Decision Process

This document is a reference architecture, not a structure selected before discovery. First map
the legacy execution path, observable contract, identity boundary, dependencies, data semantics,
side effects, failures, and operational behavior. Then compare target options and record one result:

- `fit`: the reference profile matches the evidence and may be scaffolded automatically.
- `adapt`: the profile is useful but its projects or dependencies must change; approve the explicit
    component/dependency plan and scaffold that reviewed design deliberately.
- `reject`: choose another target profile and do not apply these project boundaries.

Use the fewest components that give observed behavior clear ownership. A simple read endpoint may
not justify a domain model; an API without external integrations does not need an integrations
project merely because the reference diagram contains one. Architecture may evolve when new
evidence appears, through an updated ADR and regression-backed plan.

## Dependency Direction

When the slice review selects this profile, the allowed dependency direction is:

```mermaid
flowchart LR
    API[Api and composition root] --> APP[Application]
    API --> CONTRACTS[Contracts]
    API --> COMPAT[Compatibility]
    API --> PERSIST[Infrastructure.Persistence]
    API --> INTEGRATIONS[Infrastructure.Integrations]
    APP --> DOMAIN[Domain]
    PERSIST --> APP
    PERSIST --> DOMAIN
    INTEGRATIONS --> APP
    INTEGRATIONS --> DOMAIN
    COMPAT --> APP
    COMPAT --> CONTRACTS
```

Infrastructure references in `Api` exist only to register implementations. Controllers may
reference `Application` and `Contracts`, never infrastructure types.

## Project Responsibilities

| Project | Put here | Never put here |
| --- | --- | --- |
| `Api` | Controllers, model binding, auth, middleware, OpenAPI, DI | Business rules, SQL, `DbContext` access |
| `Contracts` | Public request/response/error DTOs, JSON metadata | Behavior, EF attributes, repositories |
| `Application` | Use cases, validation, result types, ports | `IActionResult`, HTTP context, EF types |
| `Domain` | Invariants, entities, value objects, domain services | HTTP, JSON, EF, legacy wire quirks |
| `Infrastructure.Persistence` | EF models/configuration, queries, repositories, commits | HTTP response shaping, business policy |
| `Infrastructure.Integrations` | External-system adapters | Controller or domain policy |
| `Compatibility` | Temporary legacy formatting/binding adapters | New business rules, general utilities |

Do not create a separate `Repository` project by default. Repository interfaces are application
ports and belong near the use cases that consume them. Add a separate abstractions assembly only
when multiple independently deployed applications genuinely share that contract.

## Controllers

A controller action should do five things:

1. Bind and validate transport input.
2. Enforce endpoint authorization.
3. Map the request DTO to an application command/query.
4. Invoke one use case with the request cancellation token.
5. Exhaustively translate the application result to the documented HTTP contract.

Controllers do not catch broad exceptions, call multiple repositories, begin transactions, or
return persistence entities. Large repeated result switches should move to a tested transport
result mapper, but endpoint-specific status decisions remain in the API layer.

## Application And Domain

Use one application service or handler per cohesive use case. It owns orchestration, validation
that requires policy or state, transaction intent, and result classification. It returns an
explicit result type, not `IActionResult`, exceptions for expected outcomes, or anonymous tuples.

Domain code is justified when behavior has invariants independent of transport and persistence.
Do not manufacture an anemic domain model for simple read-through catalog endpoints; an
application query and projected read model are enough.

## Persistence

Reverse-engineered EF classes remain in a clearly marked generated folder. Never edit generated
classes for behavior and never expose them outside persistence. Prefer:

- `AsNoTracking` and direct projections for reads.
- Purpose-specific repository methods and models over `IGenericRepository<T>`.
- Optimistic concurrency or affected-row checks for writes.
- Explicit transaction ownership around one use case.
- One `DbContext` per physical database or transactional boundary.
- Parameterized LINQ/raw SQL and cancellation-aware async calls.

A repository write must return a meaningful outcome or throw on invariant failure. Silent
"record disappeared, return success" behavior is forbidden.

## Contracts And Mapping

Public DTOs are explicit and stable. Use idiomatic C# property names with `JsonPropertyName`
for unusual legacy casing unless exact form-binding behavior requires otherwise.

Mapping extensions are small, pure, null-explicit, and located in the outer layer that knows
both types:

```csharp
public static CustomerDto ToDto(this CustomerReadModel source) => new(...);

public static UpdateCustomerCommand ToCommand(this UpdateCustomerRequest request) => new(...);
```

Use PascalCase (`ToDto`, not `toDto`). `dto.FromDto()` reads backward and hides the target.
If the team requires `FromDto`, use an explicit target factory such as
`Customer.CreateFromDto(dto)`. Mapping must not query a database, call an API, apply authorization,
or conceal business decisions.

Recommended locations:

- `Api/Mappings`: contract DTO to application input, application output to contract DTO.
- `Application/Mappings`: domain to application read/result models when needed.
- `Infrastructure.Persistence/Mappings`: EF entity to domain and domain to persistence state.

## Cross-Cutting Rules

- Use `TimeProvider` or an application clock port; do not call system time in business logic.
- Use structured `ILogger<T>` logging and correlation/trace identifiers without sensitive data.
- Separate liveness from readiness; readiness checks required dependencies.
- Keep secrets out of source and logs.
- Version intentional breaking contracts.
- Give each compatibility behavior an ID, test, owner, and removal condition.
- Give every intentionally deferred capability an ID, owner, target stage, review date, safeguards,
    monitoring, and acceptance criteria. Deferral must remain visible until implemented or retired.
- Define stable structured logging events for failures and anomalous handled outcomes. Support
    category-specific, audited, time-bounded diagnostic verbosity without weakening redaction.
