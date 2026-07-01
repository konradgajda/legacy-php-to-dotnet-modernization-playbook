# Phase 4: Blazor Frontend Migration

## Overview

For PHP applications with server-rendered HTML (Blade, Twig, raw PHP templates), the frontend migration moves to Blazor. This can happen **after** or **in parallel with** the API migration.

## Blazor Model Selection

| Model | Best For | Trade-offs |
|-------|----------|------------|
| **Blazor Server** | Internal apps, low-latency to server | Requires persistent SignalR connection |
| **Blazor WebAssembly** | Public-facing apps, offline capability | Larger initial download, client resources |
| **Blazor United (.NET 8+)** | Best of both — SSR + interactivity | Recommended default for new projects |

### Recommendation

Use **Blazor Web App (.NET 8+ "United" model)** with:
- Server-side rendering (SSR) for initial page loads and SEO
- Interactive Server or WebAssembly for dynamic components
- Per-page/component render mode decisions

## Blazor Architecture Decision

```mermaid
flowchart TD
    Start[Choose Blazor Model] --> Q1{Internal or Public?}

    Q1 -->|Internal app| Q2{Low latency to server?}
    Q1 -->|Public-facing| Q3{SEO important?}

    Q2 -->|Yes| Server[Blazor Server]
    Q2 -->|Mixed| United[Blazor Web App .NET 8+]

    Q3 -->|Yes| SSR[Blazor SSR + Interactive]
    Q3 -->|No| WASM[Blazor WebAssembly]

    SSR --> United
    Server --> United

    style United fill:#c8e6c9,stroke:#4caf50,stroke-width:2px
    style Start fill:#e3f2fd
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

    style B1 fill:#c8e6c9
    style B2 fill:#c8e6c9
    style B3 fill:#fff9c4
    style B4 fill:#f5f5f5
    style B5 fill:#f5f5f5
    style P1 fill:#ffcdd2
    style P2 fill:#ffcdd2
    style P3 fill:#fff9c4
    style P4 fill:#e1f5fe
    style P5 fill:#e1f5fe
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

1. **Authentication pages** (login, logout, password reset) — establishes shared auth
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
