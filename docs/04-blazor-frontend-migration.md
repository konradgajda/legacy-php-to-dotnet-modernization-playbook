# Phase 4: Blazor Frontend Migration

> **Target-profile adapter:** Blazor is the reference UI target, not a migration-kernel requirement. For another UI technology, keep page or capability inventory, contract and authorization parity, incremental routing, accessibility, state, performance, observability, rollback, and learning gates.

## Overview

For PHP applications with server-rendered HTML (Blade, Twig, raw PHP templates), the frontend migration moves to Blazor. This can happen **after** or **in parallel with** the API migration.

## Blazor Model Selection

For .NET 8 and later, use the **Blazor Web App** project model and select render modes per page or component:

| Render mode | Best for | Trade-offs |
| --- | --- | --- |
| **Static SSR** | Read-oriented pages that do not need .NET interactivity | A request is required for new server-rendered output |
| **Interactive Server** | Internal or highly interactive apps with reliable, low-latency connectivity | Requires a persistent SignalR circuit and server resources per active user |
| **Interactive WebAssembly** | Client execution, offline-tolerant behavior, or reduced server circuit load | Larger initial download and browser resource use |
| **Interactive Auto** | Server interactivity on first visit followed by WebAssembly after the bundle downloads | Both execution models must be designed, secured, tested, and operated |

### Recommendation

Use **Blazor Web App** with:
- Server-side rendering (SSR) for initial page loads and SEO
- Interactive Server, WebAssembly, or Auto only where components need interactivity
- Per-page/component render mode decisions

## Blazor Architecture Decision

```mermaid
flowchart TD
    Start[Choose render mode per page or component] --> Q1{Needs .NET interactivity?}
    Q1 -->|No| SSR[Static SSR]
    Q1 -->|Yes| Q2{Reliable low-latency connection?}
    Q2 -->|Yes| Server[Interactive Server]
    Q2 -->|No or variable| Q3{Must run in the browser?}
    Q3 -->|Yes| WASM[Interactive WebAssembly]
    Q3 -->|Progressive handoff| Auto[Interactive Auto]

    SSR --> App[Blazor Web App]
    Server --> App
    WASM --> App
    Auto --> App

```

## Frontend Migration Flow

```mermaid
flowchart LR
    subgraph "PHP (Legacy)"
        P1[Login Page]
        P2[Dashboard]
        P3[CRUD Pages]
        P4[Reports]
        P5[Settings]
    end

    subgraph "Blazor (New)"
        B1[Login Page ✅]
        B2[Dashboard ✅]
        B3[CRUD Pages 🔄]
        B4[Reports ⏳]
        B5[Settings ⏳]
    end

    P1 -.->|Migrated| B1
    P2 -.->|Migrated| B2
    P3 -.->|In Progress| B3

```

## Migration Strategy

### 4.1 Page-by-Page Migration (Strangler Fig for Frontend)

Same principle as API migration — migrate one page/feature at a time:

```
┌──────────────────────────────┐
│        Reverse Proxy          │
│  (NGINX / IIS / YARP)        │
└──┬────────────────────┬──────┘
   │                    │
┌──▼──────┐    ┌───────▼───────┐
│  PHP     │    │  Blazor App    │
│  Pages   │    │  (migrated)    │
└──────────┘    └───────────────┘
```

Route by URL path:
- `/dashboard/*` → Blazor (migrated)
- `/settings/*` → Blazor (migrated)
- `/reports/*` → PHP (not yet migrated)

### 4.2 Shared Authentication

During coexistence, both PHP and Blazor must authenticate the same user:

**Options:**
1. **Shared JWT tokens** — Both validate the same JWT
2. **Shared session store** (Redis) — Both read the same session
3. **SSO (OpenID Connect)** — Both redirect to the same identity provider (recommended for long-term)

These options have different trust, logout, rotation, claims, and failure semantics. Select one through [Authentication and Authorization Coexistence](02a-authentication-and-authorization.md) before migrating authentication pages.

### 4.3 Component Architecture

Map PHP templates to Blazor components:

| PHP Pattern | Blazor Equivalent |
|-------------|-------------------|
| Layout template (master page) | `MainLayout.razor` |
| Partial view / include | Child component `<MyComponent />` |
| Form submission (POST) | `EditForm` with `OnValidSubmit` |
| AJAX call | `HttpClient` injection + `@code` block |
| Session state | Cascading parameters / DI scoped services |
| Flash messages | `NavigationManager` + toast service |

### 4.4 UI Component Libraries

Don't reinvent common UI patterns. Use a component library:

- **MudBlazor** (free, Material Design, popular)
- **Radzen** (free tier, rich component set)
- **Syncfusion / Telerik** (commercial, enterprise features)

### 4.5 State Management

PHP relies on server session state. In Blazor:

| Scenario | Approach |
|----------|----------|
| User session | `AuthenticationStateProvider` + claims |
| Page-level state | Component `@code` block |
| Cross-component state | Scoped service injected via DI |
| Persistent state | `ProtectedBrowserStorage` or API calls |

## Migration Order (Recommended)

1. **Identity coexistence** — establish shared authentication and authorization independently of page ownership
2. **Dashboard / landing page** — high visibility, usually simple
3. **CRUD pages** — systematic, repetitive, good for building patterns
4. **Complex workflows** — forms with multi-step logic, validation
5. **Reports / data visualization** — often independent, good for parallel work

## Key Considerations

### SEO

If the PHP app has public-facing SEO-sensitive pages:
- Use Blazor SSR (static server rendering) for those pages
- Ensure proper `<meta>` tags, `<title>`, and semantic HTML
- Test with Google Search Console after migration

### Performance

- Pre-render critical pages on the server
- Lazy-load assemblies for WebAssembly mode
- Use `StreamRendering` for pages with slow data loads

### Progressive Enhancement

During transition, consider:
- Shared CSS framework (e.g., Bootstrap) between PHP and Blazor for visual consistency
- Shared navigation/header component served from one system

## Deliverables

- [ ] Blazor model chosen and documented
- [ ] Shared authentication working between PHP and Blazor
- [ ] First page migrated and accessible via routing layer
- [ ] Component library selected and base layout created
- [ ] Migration order documented per application
