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
    HOST[CompositionRoot] --> API[Api]
    HOST --> APP[Application]
    HOST --> CONTRACTS[Contracts]
    HOST --> COMPAT[Compatibility]
    HOST --> PERSIST[Infrastructure.Persistence]
    HOST --> INTEGRATIONS[Infrastructure.Integrations]
    API --> APP[Application]
    API --> CONTRACTS[Contracts]
    API --> COMPAT[Compatibility]
    APP --> DOMAIN[Domain]
    PERSIST --> APP
    PERSIST --> DOMAIN
    INTEGRATIONS --> APP
    INTEGRATIONS --> DOMAIN
    COMPAT --> APP
    COMPAT --> CONTRACTS
```

`CompositionRoot` owns process startup and implementation registration. `Api` cannot reference
infrastructure projects, so controllers are structurally unable to compile against their types.

## Project Responsibilities

| Project | Put here | Never put here |
| --- | --- | --- |
| `Api` | Controllers, model binding, auth, middleware, OpenAPI | Business rules, SQL, `DbContext` access |
| `CompositionRoot` | Process startup, configuration assembly, DI registration | Controllers, business rules, data access |
| `Contracts` | Public request/response/error DTOs, JSON metadata | Behavior, EF attributes, repositories |
| `Application` | Use cases, validation, result types, capability-specific ports | `IActionResult`, HTTP context, EF types |
| `Domain` | Invariants, entities, value objects, domain services | HTTP, JSON, EF, legacy wire quirks |
| `Infrastructure.Persistence` | EF models/configuration, queries, persistence adapters, commits | HTTP response shaping, business policy |
| `Infrastructure.Integrations` | External-system adapters | Controller or domain policy |
| `Compatibility` | Temporary legacy formatting/binding adapters | New business rules, general utilities |

Do not create a separate `Repository` project or `IGenericRepository<T>` by default. Application
ports should express use-case needs (`ICustomerLookup`, `IUpdateCustomerStore`) and belong near the
use cases that consume them; they do not need to be named repositories. Add a separate abstractions assembly only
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
- Purpose-specific query/store ports and models over `IGenericRepository<T>`.
- Optimistic concurrency or affected-row checks for writes.
- Explicit transaction ownership around one use case.
- One `DbContext` per physical database or transactional boundary.
- Parameterized LINQ/raw SQL and cancellation-aware async calls.

A persistence write must return a meaningful outcome or throw on invariant failure. Silent
"record disappeared, return success" behavior is forbidden.

### Requirement-Driven Repository Boundary

Calling an Infrastructure.Persistence implementation a repository is valid. The important boundary
is that Application owns a purpose-specific interface based on what the use case must read or write,
while the repository implements it with EF Core or another provider. Do not begin with one generic
repository operation per generated table and then force the use case through that shape.

For reads, define the required filters, ordering, paging, projection, maximum cardinality, consistency,
and cancellation behavior. Query only required columns, use no-tracking projections where appropriate,
and verify the query plan and indexes with representative data.

For writes, define the business intent, affected records, transaction boundary, concurrency behavior,
database-generated values, idempotency, and explicit not-found/conflict outcomes. Keep commits and
transactions inside Infrastructure.Persistence while the application use case owns orchestration and
outcome meaning.

## Replaceable File-Storage Adapters

A typical staged migration may move from a directory on the legacy Linux host, to an SFTP-accessible
dependency while the target runs in Kubernetes, and later to Azure Blob Storage. The Application
project should depend on a capability-specific port such as `IDocumentStore`, not on filesystem,
SFTP, Kubernetes, or Azure SDK types.

The port describes only application-required operations and outcomes. For example:

```csharp
public interface IDocumentStore
{
    Task<DocumentReadResult> ReadAsync(
        DocumentKey key,
        Stream destination,
        CancellationToken cancellationToken);

    Task<StoreDocumentResult> StoreAsync(
        DocumentKey key,
        Stream content,
        DocumentWriteOptions options,
        CancellationToken cancellationToken);
}
```

`LocalDirectoryDocumentStore`, `SftpDocumentStore`, and `BlobDocumentStore` are separate
Infrastructure.Integrations implementations. `CompositionRoot` selects and injects the approved
implementation. Controllers and application use cases contain no provider selection, connection
details, path construction, or SDK-specific exception handling.

The abstraction must not pretend the providers are identical. Define required overwrite,
idempotency, visibility, metadata, content-type, maximum-size, streaming, concurrency, and failure
semantics in the port. If the application requires atomic rename, locking, directory traversal, or
ordered listing that an object store cannot provide, record a fit-gap and redesign the workflow or
make that capability explicit.

Run one provider-neutral conformance suite against every adapter, plus provider-specific integration
tests. Changing the dependency-injection registration is safe only when the new adapter satisfies
the accepted capability contract and migration, reconciliation, rollback, monitoring, and
authoritative-writer decisions are complete.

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
