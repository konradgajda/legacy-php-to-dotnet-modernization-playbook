# Phase 2: Architecture & Migration Strategy

## Core Principle: Strangler Fig Pattern

> "The Strangler Fig application pattern involves putting a new system around the edges of an old system, letting it grow slowly until the old system is strangled."
> — Martin Fowler

This is the **lowest-risk approach** for migrating 10+ applications because:

- Legacy and new systems coexist in production
- Each endpoint migrates independently
- Instant rollback by re-routing traffic back to PHP
- No "big bang" cutover

## Architecture Overview

```
┌─────────────┐
│   Clients   │
└──────┬──────┘
       │
┌──────▼──────┐
│  API Gateway │  ← YARP / NGINX / Azure API Management
│  (Router)    │
└──┬───────┬──┘
   │       │
┌──▼──┐ ┌──▼──────────┐
│ PHP │ │ ASP.NET Core │
│(old)│ │   Web API    │
└──┬──┘ └──┬──────────┘
   │       │
┌──▼───────▼──┐
│   Database   │  ← Shared during transition
└─────────────┘
```

## Strangler Fig Progression

```mermaid
graph LR
    subgraph "Phase 1: Start"
        A1[PHP 100%] --> B1[.NET 0%]
    end

    subgraph "Phase 2: Early Migration"
        A2[PHP 80%] --> B2[.NET 20%]
    end

    subgraph "Phase 3: Midpoint"
        A3[PHP 40%] --> B3[.NET 60%]
    end

    subgraph "Phase 4: Complete"
        A4[PHP 0%] --> B4[.NET 100%]
    end

    style A1 fill:#ffcdd2
    style A2 fill:#ffcdd2
    style A3 fill:#ffcdd2
    style A4 fill:#e8f5e9
    style B1 fill:#f5f5f5
    style B2 fill:#c8e6c9
    style B3 fill:#c8e6c9
    style B4 fill:#c8e6c9
```

## Routing Architecture (YARP)

```mermaid
flowchart TB
    Client[Client Request] --> YARP[YARP Reverse Proxy]

    YARP --> RouteCheck{Route migrated?}

    RouteCheck -->|Yes - specific route| DotNet[ASP.NET Core]
    RouteCheck -->|No - catch-all| PHP[PHP Legacy]

    DotNet --> Response[Response to Client]
    PHP --> Response

    subgraph "YARP Route Table"
        R1["'/api/users/*' → .NET (Order: 1)"]
        R2["'/api/orders/*' → .NET (Order: 2)"]
        R3["'/api/**' → PHP (Order: 9999)"]
    end

    style Client fill:#e3f2fd
    style YARP fill:#fff9c4
    style DotNet fill:#c8e6c9
    style PHP fill:#ffcdd2
    style Response fill:#e1f5fe
```

## Strategy Choice: API-First Strangler Fig

### Why This Works for Web APIs

1. **Contract-driven**: Define OpenAPI specs before coding
2. **Endpoint-by-endpoint**: Migrate one route at a time
3. **Observable**: Compare responses between PHP and .NET
4. **Reversible**: Route flips back to PHP in seconds

### Migration Modes

| Mode | Description | Use When |
|------|-------------|----------|
| **Shadow** | Both systems receive traffic; .NET responses discarded | Validating correctness |
| **Canary** | Small % of traffic goes to .NET | Building confidence |
| **Full** | All traffic for endpoint goes to .NET | Proven stable |
| **Retired** | PHP endpoint decommissioned | No issues after soak period |

## Routing Layer Options

### Option A: YARP (Recommended for .NET shops)

YARP (Yet Another Reverse Proxy) by Microsoft integrates natively with ASP.NET Core.

```json
{
  "ReverseProxy": {
    "Routes": [
      {
        "RouteId": "migrated-users-api",
        "ClusterId": "dotnet-cluster",
        "Match": { "Path": "/api/users/{**catch-all}" }
      },
      {
        "RouteId": "legacy-catchall",
        "ClusterId": "php-cluster",
        "Match": { "Path": "/api/{**catch-all}" },
        "Order": 9999
      }
    ],
    "Clusters": {
      "dotnet-cluster": {
        "Destinations": {
          "primary": { "Address": "https://new-api.example.com/" }
        }
      },
      "php-cluster": {
        "Destinations": {
          "primary": { "Address": "https://legacy-api.example.com/" }
        }
      }
    }
  }
}
```

**Key benefit**: As you migrate endpoints, you add specific routes with lower `Order` values. The PHP catch-all remains the fallback.

### Option B: NGINX

```nginx
location /api/users {
    proxy_pass http://dotnet-backend;
}

location /api/ {
    proxy_pass http://php-backend;
}
```

### Option C: Azure API Management

Best for cloud-hosted APIs with complex policies (rate limiting, auth, caching).

## Database Strategy

### Shared Database (Phase 1)

During migration, both PHP and .NET connect to the same database:

- **Pro**: No data sync needed, immediate consistency
- **Con**: Schema changes must be backward-compatible

### Gradual Schema Evolution

1. Add new columns/tables needed by .NET (nullable, with defaults)
2. Migrate data access code in .NET
3. After PHP retirement, clean up legacy columns

### Database Technology Migration (Optional)

If moving from MySQL to SQL Server / PostgreSQL:

1. Keep MySQL during migration
2. After all endpoints migrated, plan separate DB migration
3. Never combine app migration + DB migration simultaneously

## Key Decisions to Make Per Application

- [ ] Which routing layer? (YARP / NGINX / API Management)
- [ ] Shared database or new schema?
- [ ] Same hosting infrastructure or new?
- [ ] Authentication strategy during coexistence?
- [ ] Monitoring and alerting approach?

## References

- [Microsoft: Strangler Fig Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)
- [YARP Documentation](https://microsoft.github.io/reverse-proxy/)
- [Martin Fowler: Strangler Fig Application](https://martinfowler.com/bliki/StranglerFigApplication.html)
