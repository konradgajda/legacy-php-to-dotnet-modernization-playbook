# Golden .NET Migration Slice

This minimal solution demonstrates `aspnet-migration-v1` dependency direction and one
thin-controller read slice. Its architecture executable loads dependency rules from the YAML
profile instead of maintaining another matrix. It intentionally uses an in-memory persistence
adapter so the architecture can compile without customer schema or infrastructure choices.

## Projects

- `GoldenMigration.Contracts`: public transport contracts.
- `GoldenMigration.Domain`: domain entities and behavior.
- `GoldenMigration.Application`: transport-neutral use case, result models, and persistence port.
- `GoldenMigration.Infrastructure.Persistence`: target-profile persistence adapter.
- `GoldenMigration.Infrastructure.Integrations`: external integration boundary.
- `GoldenMigration.Compatibility`: temporary paging compatibility behavior, metadata, and focused check.
- `GoldenMigration.Api`: HTTP controller only.
- `GoldenMigration.CompositionRoot`: executable host and dependency wiring.
- `GoldenMigration.Architecture.Tests`: executable architecture checks.

## Validate

```bash
dotnet build GoldenMigration.sln
dotnet run --project tests/GoldenMigration.Architecture.Tests/GoldenMigration.Architecture.Tests.csproj
```

Replace the in-memory adapter only after the application-specific target profile resolves database fit-gap decisions. Preserve the dependency direction and expand the architecture checks when adding frameworks or project types.
