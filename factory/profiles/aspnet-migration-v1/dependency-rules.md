# ASP.NET Migration v1 Dependency Rules

The machine-readable source of truth is [target-profile.yaml](target-profile.yaml). This document explains the intended dependency direction.

## Direction

```text
Api --------------------> Application ----> Domain
 |                             |
 +----> Contracts <------------+
 |
 +----> Compatibility --------> Contracts

CompositionRoot --------> Api, Application, Compatibility,
                           Infrastructure.Persistence,
                           Infrastructure.Integrations

Infrastructure.Persistence --> Application, Contracts, Domain
Infrastructure.Integrations -> Application, Contracts, Domain
```

Dependencies point toward policy and contracts. Infrastructure implements ports owned by `Application`; it does not become a source of business decisions.

## Required Boundaries

- `Api` binds transport input, authorizes, invokes one use case, and translates the result.
- `Contracts` contains explicit public transport types and serialization metadata.
- `Application` owns orchestration and interfaces for external capabilities.
- `Domain` contains business behavior with no ASP.NET Core, EF Core, or compatibility dependency.
- `Infrastructure.Persistence` owns database implementations and commits.
- `Infrastructure.Integrations` owns external-system implementations.
- `Compatibility` preserves identified legacy transport behavior temporarily.
- `CompositionRoot` wires implementations and contains no business logic.

## Fit-Gap Rule

If a migration slice requires a dependency not allowed by the profile, stop and record a fit-gap decision. Do not add a project reference, package, generic repository, mediator, or shared utility project merely to make the current endpoint compile.

Approved profile changes require a version increment, architecture-test updates, and a migration impact review.
