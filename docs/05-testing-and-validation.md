# Phase 5: Testing & Validation

## Principle

The migration must be **provably correct**. Every migrated endpoint or page must demonstrate behavioral equivalence with the PHP original before going live.

## Testing Pyramid for Migration

```
        ┌───────────────┐
        │  E2E / Smoke  │  ← Critical paths only
        ├───────────────┤
        │  Integration  │  ← API contract tests
        ├───────────────┤
        │     Unit      │  ← Business logic
        └───────────────┘
```

## Validation Pipeline

```mermaid
flowchart TD
    A[Endpoint Migrated to .NET] --> B[Contract Tests]
    B -->|Pass| C[Response Comparison]
    B -->|Fail| Fix1[Fix .NET Code]
    Fix1 --> B

    C -->|< 1% mismatch| D[Load Test]
    C -->|> 1% mismatch| Fix2[Investigate Differences]
    Fix2 --> C

    D -->|P95 ≤ PHP baseline| E[Shadow Mode Gate ✅]
    D -->|P95 > PHP baseline| Fix3[Optimize Performance]
    Fix3 --> D

    E --> F[Canary Deployment]
    F -->|Error rate OK| G[Full Cutover Gate ✅]
    F -->|Errors spike| H[Rollback to PHP]
    H --> Fix4[Debug & Fix]
    Fix4 --> B

    G --> I[Soak Period 2-4 weeks]
    I -->|Stable| J[Decommission PHP ✅]
    I -->|Issues found| H

    style E fill:#c8e6c9
    style G fill:#c8e6c9
    style J fill:#c8e6c9
    style H fill:#ffcdd2
```

## Response Comparison Architecture

```mermaid
flowchart LR
    Request[Incoming Request] --> Middleware[Comparison Middleware]
    Middleware --> PHP[PHP Endpoint]
    Middleware --> DotNet[.NET Endpoint]

    PHP --> Compare{Responses Match?}
    DotNet --> Compare

    Compare -->|Yes ✅| Log1[Log Success]
    Compare -->|No ❌| Log2[Log Diff + Alert]
    Log2 --> Store[(Diff Store)]

    style Compare fill:#fff3e0
    style Log1 fill:#c8e6c9
    style Log2 fill:#ffcdd2
```

## Test Types

### 5.1 Contract Tests (Most Critical)

Verify that the .NET endpoint returns the **same shape and behavior** as PHP:

```csharp
public class ContractTests : IClassFixture<WebApplicationFactory<Program>>
{
    [Theory]
    [InlineData("/api/users", HttpStatusCode.OK)]
    [InlineData("/api/users/999999", HttpStatusCode.NotFound)]
    [InlineData("/api/users", HttpStatusCode.Unauthorized)] // no token
    public async Task Endpoint_ReturnsExpectedStatusCode(string path, HttpStatusCode expected)
    {
        var response = await _client.GetAsync(path);
        response.StatusCode.Should().Be(expected);
    }
}
```

### 5.2 Response Comparison Tests

Automated comparison between PHP and .NET responses:

```csharp
public class ResponseComparisonTests
{
    [Fact]
    public async Task GetUsers_MatchesPHPResponse()
    {
        var phpResponse = await _phpClient.GetAsync("/api/users?page=1");
        var dotnetResponse = await _dotnetClient.GetAsync("/api/users?page=1");

        var phpJson = await phpResponse.Content.ReadAsStringAsync();
        var dotnetJson = await dotnetResponse.Content.ReadAsStringAsync();

        // Use a JSON diff library that ignores field ordering
        var diff = JsonDiffPatch.Diff(phpJson, dotnetJson);

        diff.Should().BeNull("responses should be identical");
    }
}
```

### 5.3 Load / Performance Tests

Ensure .NET performs at least as well as PHP:

```yaml
# k6 load test example
scenarios:
  migration_validation:
    executor: constant-arrival-rate
    rate: 100
    timeUnit: '1s'
    duration: '5m'
    preAllocatedVUs: 50
```

Key metrics to compare:
- P50, P95, P99 response times
- Error rate
- Throughput (requests/second)
- Memory usage under load

### 5.4 Data Integrity Tests

For endpoints that write data:

1. Execute the same operation against both systems
2. Compare database state afterward
3. Verify idempotency behavior matches

### 5.5 Regression Test Suite

Build a regression suite that runs on every deployment:

- Happy path for every migrated endpoint
- Error cases (404, 400, 401, 403, 500)
- Edge cases discovered during shadow mode
- Boundary values (empty strings, nulls, max lengths)

## Validation Gates

Before promoting an endpoint from one stage to the next:

| Gate | Shadow → Canary | Canary → Full | Full → Retired |
|------|-----------------|---------------|----------------|
| Contract tests passing | ✅ | ✅ | ✅ |
| Response mismatch rate | < 1% | < 0.1% | 0% for 2 weeks |
| Error rate | ≤ PHP baseline | ≤ PHP baseline | ≤ PHP baseline |
| P95 latency | ≤ 120% of PHP | ≤ 100% of PHP | N/A |
| Manual QA sign-off | Not required | Required | Not required |

## Tools

| Purpose | Recommended Tools |
|---------|-------------------|
| Unit/Integration | xUnit, NUnit, FluentAssertions |
| API testing | Postman/Newman, REST Client (VS Code) |
| Load testing | k6, NBomber, Apache JMeter |
| Contract testing | Pact, WireMock |
| Response comparison | JsonDiffPatch, custom middleware |
| E2E (Blazor) | Playwright, Selenium |
| Monitoring | Application Insights, Grafana, ELK |

## CI/CD Integration

```yaml
# GitHub Actions example
jobs:
  test-migration:
    steps:
      - name: Run contract tests
        run: dotnet test --filter "Category=Contract"

      - name: Run response comparison
        run: dotnet test --filter "Category=Comparison"
        env:
          PHP_BASE_URL: ${{ vars.PHP_STAGING_URL }}

      - name: Run load test
        run: k6 run tests/load/migration-validation.js
        if: github.ref == 'refs/heads/main'
```

## Deliverables

- [ ] Contract test suite per migrated endpoint
- [ ] Response comparison pipeline running in CI
- [ ] Load test baseline captured for PHP
- [ ] Validation gates documented and enforced
- [ ] Regression suite growing with each migration
