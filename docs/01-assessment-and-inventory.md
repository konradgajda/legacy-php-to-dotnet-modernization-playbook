# Phase 1: Assessment & Inventory

## Objective

Before writing target code, fully understand the source system and its runtime behavior. This phase produces a **Migration Inventory** — the single source of truth for every application in the pipeline.

## Process Flow

```mermaid
flowchart TD
    A[Start: Identify Legacy Application] --> B[Application Catalog]
    B --> C[Endpoint Inventory]
    C --> D[Dependency Map]
    D --> E[Risk Assessment]
    E --> F{Risk Level?}

    F -->|Low| G[Priority: Migrate First]
    F -->|Medium| H[Priority: Migrate Second]
    F -->|High| I[Priority: Migrate Last]

    G --> J[Add to Migration Backlog]
    H --> J
    I --> J

```

## Steps

### 1.1 Application Catalog

For each source application, document:

| Field | Description |
|-------|-------------|
| App Name | Human-readable identifier |
| Purpose | Business function it serves |
| Users | Approximate user count and roles |
| Criticality | High / Medium / Low business impact |
| Language/runtime version | e.g., PHP 7.4, Java 8, .NET Framework 4.8, proprietary |
| Framework/version | Source framework, platform, custom runtime, or none |
| Database | MySQL, PostgreSQL, SQLite, etc. |
| External Integrations | Payment gateways, email services, APIs consumed |
| Authentication | Session-based, JWT, OAuth, custom |
| Deployment | On-prem, cloud, shared hosting |

### 1.2 Endpoint Inventory

For each HTTP or API application:

- List every route/endpoint (method + path)
- Document request/response schemas (or capture samples)
- Identify which endpoints are actively used vs. dead code
- Note rate of change (frequently modified vs. stable)

**Tooling suggestions:**
- Use source-language reflection, framework route commands, static analysis, and runtime discovery
- For the PHP reference profile, use commands such as `php artisan route:list` for Laravel
- Capture traffic with a proxy (e.g., mitmproxy, Fiddler) in staging
- Export OpenAPI/Swagger specs if available

### 1.3 Dependency Map

For each application:

- List source packages and their target equivalents or replacement decisions
- Identify custom libraries shared across apps
- Map database stored procedures, views, triggers
- Document cron jobs, queue workers, background tasks

### 1.4 Risk Assessment

Rate each application on:

| Risk Factor | Low | Medium | High |
|-------------|-----|--------|------|
| Complexity | Simple CRUD | Business logic | Complex workflows |
| Test coverage | Good automated tests | Some tests | No tests |
| Documentation | Up to date | Partial | None |
| Integration count | 0-2 | 3-5 | 6+ |
| User impact if broken | Internal tool | Business ops | Customer-facing |

### 1.5 Migration Priority Matrix

Rank applications for migration order using:

1. **Start with low-risk, low-complexity apps** — build team confidence
2. **Then tackle medium-complexity apps** — apply lessons learned
3. **Finally address high-complexity critical apps** — with proven patterns

## Deliverables

- [ ] Completed Application Catalog spreadsheet
- [ ] Endpoint inventory per application
- [ ] Dependency map with selected target-profile mappings or unresolved fit-gap decisions identified
- [ ] Risk assessment scores
- [ ] Prioritized migration backlog

## References

- [Martin Fowler: Strangler Fig Application](https://martinfowler.com/bliki/StranglerFigApplication.html)
- [Microsoft: .NET Upgrade Assistant](https://dotnet.microsoft.com/en-us/platform/upgrade-assistant)
