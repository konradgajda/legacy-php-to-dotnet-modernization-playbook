# Phase 5: Testing & Validation

## Principle

The migration must be **evidence-backed**. Every migrated capability must provide sufficient behavioral, integration, operational, and recovery evidence against its source contract before promotion. Evidence reduces uncertainty; it does not prove unexercised behavior.

## Test Design Comes Before Target Code

Before implementing an endpoint or feature, create a test strategy that can be executed against the legacy capability and later against the target. Prefer one parameterized contract harness over separate legacy and target scripts so both systems are judged by the same rules.

The pre-implementation gate requires:

- Stable behavior and risk identifiers linked to the specification.
- Synthetic or approved sanitized fixtures, including failures, boundaries, identities, and side effects.
- An explicit oracle: assertions, snapshots, invariants, or a versioned canonical comparer.
- A legacy baseline with commands, environment, fixture version, results, and known limitations.
- A controlled negative check proving that the harness detects an intentionally wrong response, state change, authorization result, or dependency outcome.
- Review of which legacy quirks are required compatibility and which are deliberate target changes.

The harness does not need to cover every risk before coding, but the untested risks and compensating controls must be visible. A test that cannot fail for the right reason does not satisfy this gate.

Commit or otherwise checkpoint the reviewed specification, harness, fixtures, and baseline before target implementation. Keep implementation increments small, inspect their diffs, and rerun the appropriate tests at each Git checkpoint.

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

    C -->|"< 1% mismatch"| D[Load Test]
    C -->|"> 1% mismatch"| Fix2[Investigate Differences]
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

Automated comparison between PHP and .NET responses must use the same canonicalization rules as shadow validation. Compare status, selected headers, media type, and parsed body semantics rather than relying on raw JSON text equality.

```csharp
public class ResponseComparisonTests
{
    [Fact]
    public async Task GetUsers_MatchesPHPResponse()
    {
        var phpResponse = await _phpClient.GetAsync("/api/users?page=1");
        var dotnetResponse = await _dotnetClient.GetAsync("/api/users?page=1");

        var comparison = await _contractComparer.CompareAsync(
          "get-users",
          phpResponse,
          dotnetResponse);

        comparison.UnapprovedDifferences.Should().BeEmpty();
    }
}
```

    The comparer owns parsing, array-order rules, timestamp and numeric tolerances, redaction, and approved deviations. Never add a global ignore rule merely to make a failing endpoint pass. See [Canonical Response Comparison](05b-canonical-response-comparison.md).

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

Every accepted slice contributes its reusable tests to the regression suite. Do not discard migration tests after cutover. Classify them into fast per-change checks and broader pre-merge, deployment, scheduled, or release-gate suites:

- Happy path for every migrated endpoint
- Error cases (404, 400, 401, 403, 500)
- Edge cases discovered during shadow mode
- Boundary values (empty strings, nulls, max lengths)
- Every escaped defect, unexplained mismatch, or refactoring regression reproduced before its fix

Before a large refactoring, record a green baseline revision and test result. Refactor in reviewable, behavior-preserving increments; rerun the fast suite after each increment and the broader suite before merge. Keep migrations and unrelated refactoring in separate changes unless the combined risk is explicitly reviewed.

## Validation Gates

Before promoting an endpoint from one stage to the next:

The values below are starting examples, not universal standards. Each target profile must define the denominator, minimum request count, observation window, criticality adjustments, and treatment of approved differences. A low-volume critical endpoint may require zero unexplained mismatches even when a percentage appears acceptable.

| Example gate | Shadow → Canary | Canary → Full | Full → Retired |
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

- [ ] Pre-implementation testability gate reviewed
- [ ] Legacy characterization baseline and negative harness check recorded
- [ ] Contract test suite per migrated endpoint
- [ ] Response comparison pipeline running in CI
- [ ] Load test baseline captured for PHP
- [ ] Validation gates documented and enforced
- [ ] Regression suite growing with each migration
- [ ] Starting revision, test-asset checkpoint, and implementation pull request are traceable
