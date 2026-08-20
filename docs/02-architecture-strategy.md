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
        A1["Legacy 100%"] --> B1["Target 0%"]
    end

    subgraph "Phase 2: Early Migration"
        A2["Legacy 80%"] --> B2["Target 20%"]
    end

    subgraph "Phase 3: Midpoint"
        A3["Legacy 40%"] --> B3["Target 60%"]
    end

    subgraph "Phase 4: Complete"
        A4["Legacy 0%"] --> B4["Target 100%"]
    end

```

## Reference Routing Architecture (YARP)

The migration kernel requires controlled routing, observability, and rollback semantics, but not YARP specifically. This example belongs to the ASP.NET Core target profile; use an equivalent gateway, proxy, service mesh, platform router, or feature-routing mechanism for other targets.

```mermaid
flowchart TB
    Client[Client Request] --> YARP[YARP Reverse Proxy]

    YARP --> RouteCheck{Route migrated?}

    RouteCheck -->|Yes - specific route| Target[Target API]
    RouteCheck -->|No - catch-all| Legacy[Legacy API]

    Target --> Response[Response to Client]
    Legacy --> Response

    subgraph "YARP Route Table"
        R1["'/api/users/*' → .NET (Order: 1)"]
        R2["'/api/orders/*' → .NET (Order: 2)"]
        R3["'/api/**' → PHP (Order: 9999)"]
    end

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

**Key benefit**: As you migrate endpoints, you add specific routes with lower `Order` values. The PHP catch-all handles paths that do not match a more specific route. It is not automatic runtime failover when a matched .NET destination is unhealthy. Define destination health, timeouts, forwarding headers, and any explicit failback behavior separately.

See [Production Routing and Observability](02c-routing-and-observability.md) before using this minimal route-selection example in production.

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
- **Con**: Schema changes must be backward-compatible and both runtimes must agree on transaction, locking, trigger, and concurrency behavior

### Gradual Schema Evolution

1. Expand with additive changes that both runtimes tolerate.
2. Backfill separately from deployment and verify old and new read paths.
3. Move reads and writes while monitoring concurrency and reconciliation evidence.
4. Contract only after every legacy reader and writer is retired and rollback windows have closed.

See [Data and Schema Coexistence](02b-data-and-schema-coexistence.md) for transaction ownership, stored procedures, expand-and-contract changes, and rollback rules.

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

Record identity decisions using [Authentication and Authorization Coexistence](02a-authentication-and-authorization.md) and routing decisions using [Production Routing and Observability](02c-routing-and-observability.md).

## References

- [Microsoft: Strangler Fig Pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig)
- [YARP Documentation](https://microsoft.github.io/reverse-proxy/)
- [Martin Fowler: Strangler Fig Application](https://martinfowler.com/bliki/StranglerFigApplication.html)
