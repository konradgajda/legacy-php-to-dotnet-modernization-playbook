# Phase 5A: LINQPad-Based Validation Testing

> **Validation adapter:** LINQPad, Docker, PHP, and .NET are tools in the reference profile. Any replacement harness is valid when it uses the same canonical comparison rules, sanitized evidence, deterministic fixtures, write isolation, reconciliation, and promotion criteria.

## Overview

Use **LINQPad 8 Pro** as the primary testing workbench for migration validation. LINQPad provides direct database access, C# scripting, and rapid iteration — ideal for comparing thousands of API responses between PHP (legacy) and .NET (new).

## Architecture

Both the legacy PHP API and the new .NET API run in Docker containers connected to the **same synthetic or approved sanitized database copy**. Deterministic GET responses should match after contract-specific canonicalization, providing strong parity evidence over the exercised records and inputs.

Never use production or production-derived personal or confidential data unless an approved internal data-handling process explicitly permits it. Test databases, reports, and captured payloads must remain outside this public repository.

```mermaid
flowchart TD
    subgraph "Docker Compose Environment"
        LP[LINQPad 8 Pro<br/>Test Orchestrator]

        subgraph "API Containers"
            PHP[PHP Legacy API<br/>Container]
            DotNet[.NET Web API<br/>Container]
        end

        subgraph "Data Layer"
            DB[(Shared Database<br/>Docker Container)]
        end

        PHP --> DB
        DotNet --> DB
    end

    LP -->|"GET /api/..." | PHP
    LP -->|"GET /api/..." | DotNet
    LP -->|"Compare N records"| Report[1:1 Validation Report]

    LP -->|"POST/PUT/DELETE"| DotNet
    LP -->|Verify state| DB

```

### Why Same Database Matters

| Approach | Benefit |
|----------|---------|
| Both APIs → same DB | Removes data synchronization as one comparison variable; deterministic contract values should be equivalent after canonicalization |
| Scale to N records | Expands evidence across the available dataset, beyond happy-path samples |
| Docker isolation | No risk to production; reproducible environment |
| Deterministic | Same input data makes differences reproducible and diagnosable |

---

## Docker Compose: Full Test Environment

Both APIs and the database run as Docker containers — connected to the **same DB instance**. This is the key to proving 1:1 fidelity: same data in, same responses out.

```mermaid
flowchart LR
    ProdDB[(Production DB)] -->|"mysqldump / pg_dump"| Dump[SQL Dump File]
    Dump -->|docker-compose up| Stack[Full Docker Stack]
    Stack --> PHP[PHP API Container]
    Stack --> DotNet[.NET API Container]
    Stack --> DB[Shared DB Container]
    PHP --> DB
    DotNet --> DB
```

### Docker Compose (Full Stack: PHP + .NET + DB)

```yaml
# docker-compose.migration-test.yml
services:
  # ─── Database (shared by both APIs) ───
  test-db:
    image: mysql:8.0  # or postgres:16
    ports:
      - "3307:3306"
    environment:
            MYSQL_ROOT_PASSWORD: ${TEST_DB_PASSWORD:?Set TEST_DB_PASSWORD}
      MYSQL_DATABASE: app_migration_test
    volumes:
      - ./db-dumps/latest.sql:/docker-entrypoint-initdb.d/init.sql
      - db-data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 5s
      retries: 10

  # ─── Legacy PHP API ───
  php-api:
    build:
      context: ./legacy-php-app
      dockerfile: Dockerfile
    ports:
      - "8080:80"
    environment:
      DB_HOST: test-db
      DB_PORT: 3306
      DB_DATABASE: app_migration_test
      DB_USERNAME: root
    DB_PASSWORD: ${TEST_DB_PASSWORD:?Set TEST_DB_PASSWORD}
    depends_on:
      test-db:
        condition: service_healthy

  # ─── New .NET Web API ───
  dotnet-api:
    build:
      context: ./new-dotnet-app
      dockerfile: Dockerfile
    ports:
      - "5001:8080"
    environment:
            ConnectionStrings__Default: "Server=test-db;Port=3306;Database=app_migration_test;User=root;Password=${TEST_DB_PASSWORD:?Set TEST_DB_PASSWORD};"
      ASPNETCORE_ENVIRONMENT: Testing
    depends_on:
      test-db:
        condition: service_healthy

volumes:
  db-data:
```

### 1:1 Fidelity Principle

```mermaid
flowchart TD
    DB[(Same Database<br/>N records)] --> PHP[PHP API]
    DB --> DotNet[.NET API]

    PHP -->|"Response A"| Compare{A == B ?}
    DotNet -->|"Response B"| Compare

    Compare -->|"✅ For ALL N records"| Proof[Read-Parity Evidence for Corpus]
    Compare -->|"❌ Any mismatch"| Fix[Investigate & Fix .NET]
    Fix --> DotNet

```

> **If every exercised GET request matches after approved canonicalization, the migration has strong read-parity evidence for that corpus. It does not prove untested inputs, authorization, writes, concurrency, side effects, or operational behavior.**

Use the rules in [Canonical Response Comparison](05b-canonical-response-comparison.md) so this harness and production shadow comparison classify differences consistently.

### Automation Scripts

```powershell
# scripts/start-migration-test.ps1
# Brings up the full test stack: PHP API + .NET API + shared DB

param(
    [string]$ComposeFile = "docker-compose.migration-test.yml"
)

Write-Host "📦 Starting migration test environment..."
docker compose -f $ComposeFile down -v
docker compose -f $ComposeFile up -d --build

Write-Host "⏳ Waiting for services..."
$maxRetries = 30; $retries = 0; $ready = $false

do {
    Start-Sleep -Seconds 3
    $retries++
    try {
        $null = Invoke-WebRequest -Uri "http://localhost:8080/health" -UseBasicParsing -ErrorAction Stop
        $null = Invoke-WebRequest -Uri "http://localhost:5001/health" -UseBasicParsing -ErrorAction Stop
        $ready = $true
    } catch {
        Write-Host "  Attempt $retries/$maxRetries..."
    }
} while (-not $ready -and $retries -lt $maxRetries)

if ($ready) {
    Write-Host "✅ All services ready!"
    Write-Host "   PHP API:    http://localhost:8080"
    Write-Host "   .NET API:   http://localhost:5001"
    Write-Host "   Database:   localhost:3307"
    Write-Host ""
    Write-Host "🧪 Open LINQPad and run comparison scripts."
} else {
    Write-Host "❌ Startup failed. Run: docker compose -f $ComposeFile logs"
}
```

```powershell
# scripts/reset-test-db.ps1
# Resets the Docker DB to a clean state (run between destructive write tests)

param(
    [string]$ComposeFile = "docker-compose.migration-test.yml"
)

Write-Host "🔄 Resetting database..."
docker compose -f $ComposeFile down -v
docker compose -f $ComposeFile up -d

do {
    Start-Sleep -Seconds 2
    $health = docker inspect --format='{{.State.Health.Status}}' "test-db"
} while ($health -ne "healthy")

Write-Host "✅ Database reset. Both APIs reconnected to fresh data."
```

---

## Strategy 1: GET Endpoint Mass Comparison (Read-Parity Evidence at Scale)

### Concept

Both APIs hit the same database. Query **every record** (or a configurable N) through both APIs. If all responses match after approved canonicalization, the result is strong read-parity evidence for the exercised endpoints, records, identities, and parameters. It does not cover untested behavior or operational conditions.

```mermaid
flowchart TD
    DB[(Shared DB<br/>N records)] --> Query[Query all IDs from DB]
    Query --> Loop[For each ID: call PHP + .NET]

    Loop --> PHP["PHP: GET /api/users/{id}"]
    Loop --> DotNet[".NET: GET /api/users/{id}"]

    PHP --> Diff{JSON Diff}
    DotNet --> Diff

    Diff -->|Match| Count[Increment pass counter]
    Diff -->|Mismatch| Log[Log diff + record ID]

    Count --> Next{More IDs?}
    Log --> Next
    Next -->|Yes| Loop
    Next -->|No| Report

    Report --> Result{"pass_count == N ?"}
    Result -->|Yes| Proven["✅ READ PARITY<br/>All exercised records match"]
    Result -->|No| Failed["❌ {failures} / {N} failed"]

```

### Scaling Strategy

| Scale Level | Records | Purpose |
|-------------|---------|---------|
| Smoke | 10-50 | Quick sanity check during development |
| Sample | 500-1000 | Validate common patterns and edge cases |
| Full | ALL available records | Broad read-parity evidence for the selected endpoints and parameters before cutover |

> A large corpus increases coverage and can reveal long-tail data semantics. It is not statistical certainty unless the sampling design supports that claim, and it does not replace authorization, write, concurrency, side-effect, performance, failure, or operational evidence.

```mermaid
flowchart TD
    Start[Load Endpoint List] --> Loop[For Each Endpoint + Parameters]
    Loop --> CallPHP[Call PHP API]
    Loop --> CallDotNet[Call .NET API]
    CallPHP --> Compare{Responses Match?}
    CallDotNet --> Compare

    Compare -->|✅ Match| LogPass[Log: PASS]
    Compare -->|❌ Mismatch| LogFail[Log: FAIL + Diff]

    LogPass --> Next{More endpoints?}
    LogFail --> Next
    Next -->|Yes| Loop
    Next -->|No| Report[Generate Report]

```

### LINQPad Script: GET Comparison Loop

```csharp
// LINQPad 8 - C# Program
// NuGet: System.Net.Http.Json, JsonDiffPatch.Net

const string PhpBaseUrl = "http://localhost:8080";       // PHP container
const string DotNetBaseUrl = "http://localhost:5001";    // .NET container
// Both hit the same database; compare using the approved canonical contract.

// Define all endpoints to test (can load from file/DB)
var endpoints = new[]
{
    new { Method = "GET", Path = "/api/users", Params = new[] { "?page=1&per_page=50", "?page=2&per_page=50" } },
    new { Method = "GET", Path = "/api/users/{id}", Params = Enumerable.Range(1, 500).Select(i => $"/{i}").ToArray() },
    new { Method = "GET", Path = "/api/orders", Params = new[] { "?status=active", "?status=completed" } },
    new { Method = "GET", Path = "/api/products", Params = new[] { "?category=electronics", "?category=clothing" } },
};

var phpClient = new HttpClient { BaseAddress = new Uri(PhpBaseUrl) };
var dotnetClient = new HttpClient { BaseAddress = new Uri(DotNetBaseUrl) };

// Add auth tokens
phpClient.DefaultRequestHeaders.Authorization = new("Bearer", "PHP_TOKEN_HERE");
dotnetClient.DefaultRequestHeaders.Authorization = new("Bearer", "DOTNET_TOKEN_HERE");

var results = new List<ComparisonResult>();

foreach (var endpoint in endpoints)
{
    foreach (var param in endpoint.Params)
    {
        var fullPath = endpoint.Path.Contains("{id}")
            ? endpoint.Path.Replace("/{id}", param)
            : endpoint.Path + param;

        try
        {
            var phpTask = phpClient.GetStringAsync(fullPath);
            var dotnetTask = dotnetClient.GetStringAsync(fullPath);

            await Task.WhenAll(phpTask, dotnetTask);

            var phpJson = JToken.Parse(await phpTask);
            var dotnetJson = JToken.Parse(await dotnetTask);

            var diff = new JsonDiffPatch().Diff(phpJson, dotnetJson);

            results.Add(new ComparisonResult
            {
                Endpoint = fullPath,
                Status = diff == null ? "PASS" : "FAIL",
                Diff = diff?.ToString(),
                PhpStatusCode = 200,
                DotNetStatusCode = 200
            });
        }
        catch (HttpRequestException ex)
        {
            results.Add(new ComparisonResult
            {
                Endpoint = fullPath,
                Status = "ERROR",
                Diff = ex.Message
            });
        }
    }
}

// Output results in LINQPad
results.Where(r => r.Status != "PASS").Dump("❌ Failures & Errors");
results.GroupBy(r => r.Status)
    .Select(g => new { Status = g.Key, Count = g.Count() })
    .Dump("📊 Summary");

// Export to file
var reportPath = @"C:\migration-tests\comparison-report.json";
File.WriteAllText(reportPath, JsonSerializer.Serialize(results, new JsonSerializerOptions { WriteIndented = true }));
$"Report saved to {reportPath}".Dump();

record ComparisonResult
{
    public string Endpoint { get; init; }
    public string Status { get; init; }
    public string? Diff { get; init; }
    public int PhpStatusCode { get; init; }
    public int DotNetStatusCode { get; init; }
}
```

### Advanced: Load Endpoint Params from Database

```csharp
// Pull real IDs from the database for comprehensive testing
var dbPassword = Environment.GetEnvironmentVariable("TEST_DB_PASSWORD")
    ?? throw new InvalidOperationException("Set TEST_DB_PASSWORD before running this script.");
var conn = new MySqlConnection($"Server=localhost;Port=3307;Database=app;User=root;Password={dbPassword};");

// Get all user IDs to test
var userIds = await conn.QueryAsync<int>("SELECT id FROM users WHERE is_active = 1 LIMIT 1000");
var orderIds = await conn.QueryAsync<int>("SELECT id FROM orders WHERE created_at > '2025-01-01' LIMIT 2000");

// Build endpoint list dynamically
var dynamicEndpoints = userIds.Select(id => $"/api/users/{id}")
    .Concat(orderIds.Select(id => $"/api/orders/{id}"))
    .ToList();

$"Testing {dynamicEndpoints.Count} endpoints...".Dump();
```

---

## Strategy 2: Write Operation Scenarios (POST/PUT/PATCH/DELETE)

### Concept

For mutating endpoints, execute against .NET API pointing to the Docker DB, then verify the database state matches expectations.

```mermaid
flowchart TD
    Start[Reset Docker DB to Clean State] --> Scenario[Execute Test Scenario]

    Scenario --> Call["Call .NET API (POST/PUT/DELETE)"]
    Call --> Verify{Verification Method}

    Verify -->|Option A| DBCheck[Query DB Directly]
    Verify -->|Option B| GETCheck[Call GET endpoint]
    Verify -->|Option C| Both[DB + GET Check]

    DBCheck --> Assert[Assert Expected State]
    GETCheck --> Assert
    Both --> Assert

    Assert -->|✅ Pass| Next[Next Scenario]
    Assert -->|❌ Fail| LogFail[Log Failure + Details]
    LogFail --> Next

    Next --> Reset{Need DB Reset?}
    Reset -->|Yes - destructive test| Start
    Reset -->|No - additive test| Scenario

```

### LINQPad Script: Write Operation Testing

```csharp
// LINQPad 8 - C# Program
// Tests POST/PUT/DELETE operations against .NET API + Docker DB

const string DotNetBaseUrl = "http://localhost:5001";    // .NET container (Docker)
var dbPassword = Environment.GetEnvironmentVariable("TEST_DB_PASSWORD")
    ?? throw new InvalidOperationException("Set TEST_DB_PASSWORD before running this script.");
var dbConnectionString = $"Server=localhost;Port=3307;Database=app_migration_test;User=root;Password={dbPassword};";

var client = new HttpClient { BaseAddress = new Uri(DotNetBaseUrl) };
client.DefaultRequestHeaders.Authorization = new("Bearer", "TEST_TOKEN");

var conn = new MySqlConnection(dbConnectionString);
var scenarios = new List<ScenarioResult>();

// ═══════════════════════════════════════════════════
// SCENARIO 1: Create a new user (POST)
// ═══════════════════════════════════════════════════
{
    var payload = new { name = "Test User", email = $"test-{Guid.NewGuid():N}@example.com", role = "user" };
    var response = await client.PostAsJsonAsync("/api/users", payload);
    var created = await response.Content.ReadFromJsonAsync<JsonElement>();
    var newId = created.GetProperty("id").GetInt32();

    // Verify via DB
    var dbUser = await conn.QuerySingleOrDefaultAsync(
        "SELECT name, email, role, is_active FROM users WHERE id = @Id", new { Id = newId });

    scenarios.Add(new ScenarioResult
    {
        Name = "POST /api/users - Create user",
        HttpStatus = (int)response.StatusCode,
        Passed = dbUser != null
            && dbUser.name == payload.name
            && dbUser.email == payload.email
            && dbUser.is_active == 1,
        Details = dbUser != null ? "DB state matches" : "User not found in DB"
    });

    // Verify via GET endpoint
    var getResponse = await client.GetFromJsonAsync<JsonElement>($"/api/users/{newId}");
    scenarios.Add(new ScenarioResult
    {
        Name = "GET /api/users/{id} - Read back created user",
        HttpStatus = 200,
        Passed = getResponse.GetProperty("email").GetString() == payload.email,
        Details = "GET returns created user"
    });
}

// ═══════════════════════════════════════════════════
// SCENARIO 2: Update user (PUT)
// ═══════════════════════════════════════════════════
{
    // Get an existing user to update
    var existingId = await conn.QuerySingleAsync<int>("SELECT id FROM users LIMIT 1");
    var updatePayload = new { name = "Updated Name", email = $"updated-{Guid.NewGuid():N}@example.com" };

    var response = await client.PutAsJsonAsync($"/api/users/{existingId}", updatePayload);

    // Verify via DB
    var dbUser = await conn.QuerySingleAsync(
        "SELECT name, email FROM users WHERE id = @Id", new { Id = existingId });

    scenarios.Add(new ScenarioResult
    {
        Name = $"PUT /api/users/{existingId} - Update user",
        HttpStatus = (int)response.StatusCode,
        Passed = dbUser.name == updatePayload.name && dbUser.email == updatePayload.email,
        Details = $"DB updated: name={dbUser.name}, email={dbUser.email}"
    });
}

// ═══════════════════════════════════════════════════
// SCENARIO 3: Delete user (DELETE)
// ═══════════════════════════════════════════════════
{
    // Create a user to delete
    var sacrificial = await conn.QuerySingleAsync<int>(
        "INSERT INTO users (name, email, role, is_active) VALUES ('ToDelete', 'delete@test.com', 'user', 1); SELECT LAST_INSERT_ID();");

    var response = await client.DeleteAsync($"/api/users/{sacrificial}");

    // Verify: either hard delete or soft delete
    var dbUser = await conn.QuerySingleOrDefaultAsync(
        "SELECT id, is_active FROM users WHERE id = @Id", new { Id = sacrificial });

    var passed = dbUser == null || dbUser.is_active == 0; // hard or soft delete

    scenarios.Add(new ScenarioResult
    {
        Name = $"DELETE /api/users/{sacrificial} - Delete user",
        HttpStatus = (int)response.StatusCode,
        Passed = passed,
        Details = dbUser == null ? "Hard deleted" : $"Soft deleted (is_active={dbUser.is_active})"
    });
}

// ═══════════════════════════════════════════════════
// REPORT
// ═══════════════════════════════════════════════════
scenarios.Dump("📋 Write Operation Test Results");
scenarios.GroupBy(s => s.Passed)
    .Select(g => new { Result = g.Key ? "✅ PASS" : "❌ FAIL", Count = g.Count() })
    .Dump("📊 Summary");

record ScenarioResult
{
    public string Name { get; init; }
    public int HttpStatus { get; init; }
    public bool Passed { get; init; }
    public string Details { get; init; }
}
```

---

## Database Reset Automation

### Between Destructive Tests

```csharp
// LINQPad utility: Reset DB to clean state
async Task ResetDatabase()
{
    "🔄 Resetting test database...".Dump();

    // Option A: Docker restart with fresh dump
    var process = Process.Start(new ProcessStartInfo
    {
        FileName = "powershell",
        Arguments = "-File ./scripts/restore-test-db.ps1",
        RedirectStandardOutput = true
    });
    await process.WaitForExitAsync();

    // Option B: Run cleanup SQL (faster for partial resets)
    using var conn = new MySqlConnection(dbConnectionString);
    await conn.ExecuteAsync(@"
        DELETE FROM orders WHERE created_at > @CutoffDate;
        DELETE FROM users WHERE email LIKE '%@test.com';
        -- Reset auto-increment if needed
        ALTER TABLE users AUTO_INCREMENT = (SELECT MAX(id) + 1 FROM users);
    ", new { CutoffDate = DateTime.Today });

    "✅ Database reset complete".Dump();
}
```

---

## Test Execution Workflow

```mermaid
flowchart TD
    A[Start Test Session] --> B[Run: restore-test-db.ps1]
    B --> C[Start .NET API locally]
    C --> D[Run GET Comparison Loop]
    D --> E{All GET tests pass?}

    E -->|Yes ✅| F[Run Write Scenarios]
    E -->|No ❌| G[Fix .NET code, re-run]
    G --> D

    F --> H[Verify DB State]
    H --> I{All writes correct?}

    I -->|Yes ✅| J[Reset DB]
    I -->|No ❌| K[Debug + Fix]
    K --> B

    J --> L[Run Edge Case Scenarios]
    L --> M[Generate Final Report]
    M --> N[✅ Ready for Shadow Mode]

```

---

## LINQPad Project Structure

Organize your LINQPad scripts:

```
linqpad-migration-tests/
├── _config.linq              # Shared connection strings, base URLs
├── _helpers.linq             # Common utilities (HTTP clients, diff, reporting)
├── 01-get-comparison/
│   ├── users-endpoints.linq
│   ├── orders-endpoints.linq
│   └── full-comparison-loop.linq
├── 02-write-scenarios/
│   ├── create-scenarios.linq
│   ├── update-scenarios.linq
│   ├── delete-scenarios.linq
│   └── complex-workflows.linq
├── 03-edge-cases/
│   ├── auth-failures.linq
│   ├── validation-errors.linq
│   └── concurrent-access.linq
└── 04-reports/
    └── generate-summary.linq
```

---

## Key Benefits of LINQPad Approach

| Benefit | Description |
|---------|-------------|
| **Rapid iteration** | Edit and run immediately, no build step |
| **Direct DB access** | Query both API results and DB state in one script |
| **Rich output** | `.Dump()` renders tables, objects, diffs beautifully |
| **Reusable** | Save scripts as `.linq` files, share with team |
| **Pro features** | NuGet support, autocomplete, cross-database queries |
| **No test framework overhead** | Faster than setting up xUnit for exploratory validation |

## When to Graduate to xUnit

LINQPad is great for **exploratory validation and initial migration testing**. Move scenarios to a proper test project when:

- Tests need to run in CI/CD pipelines
- You want automated regression on every deploy
- The team needs to run tests without LINQPad installed
- Tests become stable enough to formalize

```mermaid
flowchart LR
    LP[LINQPad Scripts] -->|"Validated and repeatable"| XUnit[xUnit Test Project]
    LP -->|"Exploratory/ad-hoc"| LP
    XUnit -->|"CI/CD Pipeline"| Auto[Automated Regression]

```
