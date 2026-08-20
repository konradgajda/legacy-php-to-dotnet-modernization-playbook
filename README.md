# Legacy PHP to .NET Modernization Playbook

How to migrate legacy PHP APIs to ASP.NET Core with minimum regression risk, using inventory, compatibility tests, endpoint-by-endpoint replacement, AI-assisted analysis, and controlled cutover.

## Playbook Phases

| # | Phase | Description |
|---|-------|-------------|
| 1 | [Assessment & Inventory](docs/01-assessment-and-inventory.md) | Catalog apps, endpoints, dependencies, and risk |
| 2 | [Architecture Strategy](docs/02-architecture-strategy.md) | Strangler Fig pattern, YARP routing, database strategy |
| 3 | [Web API Migration](docs/03-web-api-migration.md) | Endpoint-by-endpoint migration with shadow/canary modes |
| 3A | [Layer-by-Layer Migration](docs/03a-layer-by-layer-migration.md) | Controllers → DAL (EF Core) → Business layer rebuild |
| 4 | [Blazor Frontend Migration](docs/04-blazor-frontend-migration.md) | Page-by-page frontend migration to Blazor |
| 5 | [Testing & Validation](docs/05-testing-and-validation.md) | Contract tests, response comparison, validation gates |
| 5A | [LINQPad Validation Testing](docs/05a-linqpad-validation-testing.md) | Mass GET comparison, write scenarios, Docker DB, automation |
| 6 | [Cutover & Rollback](docs/06-cutover-and-rollback.md) | Staged rollout, instant rollback, monitoring |
| 7 | [AI-Assisted Analysis](docs/07-ai-assisted-analysis.md) | Using AI for code translation and test generation |
| 8 | [Lessons Learned](docs/08-lessons-learned.md) | Reusable engineering lessons without customer-specific details |
| 9 | [Migration Factory](docs/09-migration-factory.md) | Operating model, automation boundaries, gates, and metrics |
| 10 | [Publication Safety](docs/10-publication-safety.md) | Data ownership and public-release review controls |

## Reusable Templates

- [Application Migration Inventory](templates/application-inventory.md)
- [Endpoint Migration Specification](templates/endpoint-specification.md)
- [Migration Slice Checklist](templates/migration-slice-checklist.md)

Templates are intentionally empty and organization-neutral. Completed customer
inventories, source captures, designs, and generated deliverables must remain in
repositories owned by the relevant organization.

## Migration Flow Overview

```mermaid
flowchart LR
    A[📋 Assessment] --> B[🏗️ Architecture]
    B --> C[🔌 Web API Migration]
    B --> D[🖥️ Blazor Frontend]
    C --> E[🧪 Testing & Validation]
    D --> E
    E --> F[🚀 Cutover & Rollback]
    F --> G[✅ Decommission PHP]

    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style C fill:#e8f5e9
    style D fill:#e8f5e9
    style E fill:#fff3e0
    style F fill:#fce4ec
    style G fill:#e8f5e9
```

## Strangler Fig Pattern (Core Strategy)

```mermaid
graph TB
    Client[👤 Client] --> Gateway[API Gateway / YARP]

    Gateway -->|Migrated endpoints| DotNet[ASP.NET Core Web API]
    Gateway -->|Not yet migrated| PHP[Legacy PHP API]

    DotNet --> DB[(Shared Database)]
    PHP --> DB

    subgraph Migration Progress
        direction LR
        S1[Shadow Mode] --> S2[Canary 10%]
        S2 --> S3[Canary 50%]
        S3 --> S4[Full Cutover]
        S4 --> S5[PHP Retired]
    end

    style Client fill:#e3f2fd
    style Gateway fill:#fff9c4
    style DotNet fill:#c8e6c9
    style PHP fill:#ffcdd2
    style DB fill:#f5f5f5
```

## Key Principles

- **Strangler Fig Pattern** — run PHP and .NET side-by-side, migrate one endpoint at a time
- **Always reversible** — instant rollback to PHP at any point
- **Provably correct** — contract tests and response comparison before cutover
- **Low risk first** — start with simple apps to build confidence and patterns

## Sources & References

- [Martin Fowler: Strangler Fig Application](https://martinfowler.com/bliki/StranglerFigApplication.html)
- [Microsoft: Strangler Fig Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)
- [YARP (Yet Another Reverse Proxy)](https://microsoft.github.io/reverse-proxy/)
- [ASP.NET Core Documentation](https://learn.microsoft.com/en-us/aspnet/core/)
- [Blazor Documentation](https://learn.microsoft.com/en-us/aspnet/core/blazor/)
