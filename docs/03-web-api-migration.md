# Phase 3: Web API Migration (Endpoint-by-Endpoint)

> **Reference profile:** This chapter applies the technology-agnostic migration kernel to legacy PHP HTTP APIs and an ASP.NET Core target. For another technology pair, preserve the slice lifecycle, evidence, single-writer, verification, transition, and learning rules while replacing stack-specific implementation details.

## Principle

Migrate one endpoint at a time. Never rewrite more than you can test and roll back in a single sprint.

## Endpoint Migration Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Identified: Endpoint selected
    Identified --> Documented: Capture contract
    Documented --> Built: .NET implementation
    Built --> Shadow: Deploy in shadow mode
    Shadow --> Canary: Response comparison clean
    Canary --> Full: Error rate acceptable
    Full --> Retired: Soak period passed

    Shadow --> Built: Mismatches found
    Canary --> Shadow: Errors detected
    Full --> Canary: Rollback triggered

    note right of Shadow
        Both PHP and .NET receive traffic.
        .NET responses compared but not served.
    end note

    note right of Canary
        10% → 25% → 50% → 100%
        traffic gradually shifted to .NET
    end note
```

## Traffic Routing During Migration

```mermaid
sequenceDiagram
    participant C as Client
    participant G as API Gateway
    participant N as .NET (new)
    participant P as PHP (legacy)

    Note over G: Shadow Mode
    C->>G: GET /api/users/123
    G->>P: Forward request
    G->>N: Forward request (async)
    P-->>G: Response (served)
    N-->>G: Response (compared, discarded)
    G-->>C: PHP response

    Note over G: Full Cutover
    C->>G: GET /api/users/123
    G->>N: Forward request
    N-->>G: Response
    G-->>C: .NET response
```

## Pre-Migration Checklist (Per Endpoint)

- [ ] Endpoint documented (method, path, request/response schema)
- [ ] Existing behavior captured (sample requests/responses saved)
- [ ] Acceptance criteria defined
- [ ] .NET project scaffolded and CI/CD running
- [ ] Routing layer ready to switch traffic

## Step-by-Step Process

### 3.1 Capture Current Behavior

Before touching any code, record the contract:

```bash
# Record sample requests/responses
curl -X GET https://legacy.app/api/users/123 \
  -H "Authorization: Bearer $TOKEN" \
  -o response-users-123.json -w "%{http_code}"
```

Create contract tests (or use tools like Pact, WireMock):

```csharp
[Fact]
public async Task GetUser_ReturnsExpectedShape()
{
    var response = await _client.GetAsync("/api/users/123");
    response.StatusCode.Should().Be(HttpStatusCode.OK);

    var user = await response.Content.ReadFromJsonAsync<UserDto>();
    user.Id.Should().Be(123);
    user.Email.Should().NotBeNullOrEmpty();
}
```

### 3.2 Build the .NET Endpoint

Key decisions for each endpoint:

| Concern | PHP Pattern | .NET Equivalent |
|---------|-------------|-----------------|
| Routing | Custom router / framework | Attribute routing / Minimal APIs |
| Validation | Manual / framework rules | FluentValidation / Data Annotations |
| ORM | Eloquent / Doctrine / raw SQL | Entity Framework Core / Dapper |
| Auth | Session / custom JWT | ASP.NET Identity / JWT Bearer |
| Error handling | try-catch + HTTP codes | Exception middleware + ProblemDetails |
| Logging | Monolog / custom | Serilog / built-in ILogger |

### 3.3 Handle PHP-to-C# Type Differences

PHP is loosely typed. Expect these common issues:

| PHP Behavior | C# Handling |
|-------------|-------------|
| `null` returned as empty string `""` | Use nullable types `string?` |
| Arrays are both lists and dictionaries | Use `List<T>` or `Dictionary<K,V>` explicitly |
| Timestamps as strings | Parse to `DateTimeOffset` |
| Boolean as `0`/`1`/`"true"`/`"false"` | Custom JSON converter if needed |
| Numeric strings `"123"` | Parse in DTO or use custom binder |

### 3.4 Parallel Validation (Shadow Mode)

For side-effect-free reads, send equivalent requests to both systems, return the PHP response to the client, and compare the .NET response out of band. The comparison path must not increase client latency or make target availability part of the legacy request's success path.

| Concern | Required behavior |
| --- | --- |
| Authoritative response | Return the legacy response until the endpoint enters canary mode |
| Eligible methods | Duplicate `GET` and `HEAD` only by default |
| Writes | Never duplicate live `POST`, `PUT`, `PATCH`, or `DELETE` requests unless the target is explicitly side-effect-suppressed |
| Request fidelity | Preserve identity, tenant, locale, headers, query order semantics, and body bytes required by the contract |
| Isolation | Apply a shorter target timeout and never fail the legacy response when target comparison fails |
| Correlation | Record one comparison ID across gateway, legacy, target, and diff result |
| Sensitive data | Redact or hash protected fields before storing comparison evidence |

Validate writes with synthetic scenarios, a sanitized database copy, transaction rollback where supported, or captured requests replayed in an isolated environment. Canary mode should keep exactly one authoritative writer for each request.

See [Canonical Response Comparison](05b-canonical-response-comparison.md) for normalization and mismatch rules.

### 3.5 Route Traffic to .NET

Once validation passes:

1. **Shadow mode**: Duplicate eligible reads, serve PHP responses, and compare .NET responses out of band
2. **Canary** (1 week): 10% → 25% → 50% → 100% of real traffic to .NET
3. **Full cutover**: All traffic to .NET
4. **Soak period** (2-4 weeks): Monitor before decommissioning PHP

### 3.6 Decommission PHP Endpoint

After soak period with no issues:

- Remove PHP route/controller code
- Update API documentation
- Remove shadow comparison if active
- Update dependency map

## Common Patterns to Port

### Authentication/Authorization

```csharp
// Program.cs
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.TokenValidationParameters = new TokenValidationParameters
        {
            ValidateIssuer = true,
            ValidIssuer = builder.Configuration["Jwt:Issuer"],
            ValidateAudience = true,
            ValidAudience = builder.Configuration["Jwt:Audience"],
            ValidateLifetime = true,
            IssuerSigningKey = new SymmetricSecurityKey(
                Encoding.UTF8.GetBytes(builder.Configuration["Jwt:Key"]!))
        };
    });
```

### Pagination

```csharp
public record PagedResponse<T>(
    IEnumerable<T> Data,
    int Page,
    int PageSize,
    int TotalCount,
    int TotalPages);
```

### Error Responses (ProblemDetails)

```csharp
// Consistent error format matching PHP responses if needed
builder.Services.AddProblemDetails(options =>
{
    options.CustomizeProblemDetails = context =>
    {
        context.ProblemDetails.Extensions["traceId"] =
            context.HttpContext.TraceIdentifier;
    };
});
```

## Deliverables Per Endpoint

- [ ] Contract tests passing
- [ ] Shadow mode comparison clean (< 1% mismatch)
- [ ] Load test confirming performance parity or better
- [ ] Canary rollout completed
- [ ] PHP endpoint decommissioned
- [ ] Documentation updated
