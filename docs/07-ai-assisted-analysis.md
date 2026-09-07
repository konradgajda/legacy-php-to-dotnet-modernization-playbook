# Phase 7: AI-Assisted Analysis & Code Translation

> **Reference examples:** The PHP-to-C# prompts and code illustrate one profile pair. AI governance is technology-agnostic: ground work in repository evidence, follow the selected target profile, preserve traceability, protect sensitive data, and require the same executable validation as human-written changes.

## Overview

AI tools can significantly accelerate the migration process, but they are **accelerators, not replacements** for engineering judgment. Use them for analysis, translation scaffolding, and test generation.

## Reusable Copilot Agents

For installation, model assignment, handoffs, delegation and quality gates, use the
[Copilot Multi-Model Workflow](07a-copilot-multi-model-workflow.md) and its
[reusable agent bundle](../templates/copilot-multi-model/README.md). Before generating target
implementation code, establish and review legacy-baseline tests and demonstrate that the harness
detects a controlled known-bad result. The workflow below includes that prerequisite.

## AI-Assisted Workflow

```mermaid
flowchart TD
    A[Select PHP Endpoint] --> B[AI: Analyze & Explain Logic]
    B --> T[AI: Establish Legacy Baseline Tests]
    T --> U[Human: Review Known-Bad Harness Evidence]
    U --> C[AI: Generate C# Scaffold]
    C --> D[Human: Review Architecture]
    D --> E{Acceptable?}

    E -->|Yes| F[AI: Generate Test Cases]
    E -->|No| G[Human: Redesign]
    G --> C

    F --> H[Human: Run Tests]
    H --> I{Tests Pass?}

    I -->|Yes| J[Deploy to Shadow Mode]
    I -->|No| K[AI: Assist Debugging]
    K --> L[Human: Fix Issues]
    L --> H

    J --> M[Validation Gates]
    M --> N[Production Cutover]

```

AI-assisted and human-driven steps are identified directly in their node labels so the diagram does not depend on color.

## Use Cases

### 7.1 Codebase Analysis

Use AI to quickly understand legacy PHP code:

- **Summarize modules**: "What does this PHP controller do?"
- **Identify patterns**: "What design patterns does this codebase use?"
- **Find dead code**: "Which methods in this class are never called?"
- **Map dependencies**: "What external services does this module call?"

### 7.2 Code Translation (PHP → C#)

AI can generate a **first draft** of C# code from PHP:

**Input (PHP):**
```php
public function getActiveUsers(Request $request): JsonResponse
{
    $page = $request->input('page', 1);
    $perPage = $request->input('per_page', 20);

    $users = User::where('is_active', true)
        ->orderBy('created_at', 'desc')
        ->paginate($perPage, ['*'], 'page', $page);

    return response()->json([
        'data' => $users->items(),
        'total' => $users->total(),
        'page' => $users->currentPage(),
        'per_page' => $users->perPage(),
    ]);
}
```

**Profile-Conforming Scaffold (C#) — still requires review:**

`Contracts` owns the transport types:

```csharp
public sealed record UserResponse(int Id, string Name, string Email);

public sealed record PagedResponse<T>(
    IReadOnlyList<T> Data,
    int Total,
    int Page,
    int PerPage);
```

`Api` owns HTTP concerns and invokes one application use case:

```csharp
[HttpGet("active")]
public async Task<ActionResult<PagedResponse<UserResponse>>> GetActiveUsers(
    [FromQuery] int page = 1,
    [FromQuery] int perPage = 20,
    CancellationToken cancellationToken = default)
{
    var result = await _getActiveUsers.ExecuteAsync(page, perPage, cancellationToken);
    return Ok(result);
}
```

`Application` owns input normalization and the persistence abstraction:

```csharp
public interface IGetActiveUsers
{
    Task<PagedResponse<UserResponse>> ExecuteAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken);
}

public interface IActiveUserReader
{
    Task<PagedResponse<UserResponse>> ReadAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken);
}

public sealed class GetActiveUsers(IActiveUserReader reader) : IGetActiveUsers
{
    public Task<PagedResponse<UserResponse>> ExecuteAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken)
        => reader.ReadAsync(
            Math.Max(page, 1),
            Math.Clamp(perPage, 1, 100),
            cancellationToken);
}
```

`Infrastructure.Persistence` owns the EF Core query:

```csharp
public sealed class EfActiveUserReader(AppDbContext context) : IActiveUserReader
{
    public async Task<PagedResponse<UserResponse>> ReadAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken)
    {
        var query = context.Users
            .AsNoTracking()
            .Where(user => user.IsActive)
            .OrderByDescending(user => user.CreatedAt);

        var total = await query.CountAsync(cancellationToken);
        var users = await query
            .Skip((page - 1) * perPage)
            .Take(perPage)
            .Select(user => new UserResponse(user.Id, user.Name, user.Email))
            .ToListAsync(cancellationToken);

        return new PagedResponse<UserResponse>(users, total, page, perPage);
    }
}
```

The exact projects and patterns come from the versioned target profile, not from the endpoint prompt. See [Make Architecture an Executable Contract](09-migration-factory.md#make-architecture-an-executable-contract).

### 7.3 Test Generation

AI can generate test cases from endpoint documentation or PHP test files:

- Convert PHPUnit tests to xUnit
- Generate edge case tests from API schemas
- Create load test scripts from traffic patterns

### 7.4 Documentation Generation

- Generate OpenAPI specs from PHP route definitions
- Create migration notes from code diffs
- Produce architecture diagrams from code analysis

## Guidelines for AI-Assisted Migration

### DO ✅

- Use AI for **initial scaffolding** of C# code
- Let AI generate **boilerplate** (DTOs, mappings, CRUD operations)
- Use AI to **explain complex PHP logic** before porting
- Generate **test cases** from specifications
- Use AI for **code review** of translated code

### DON'T ❌

- Trust AI output without **thorough review and testing**
- Skip understanding the PHP logic before translating
- Use AI-generated code in production without **contract tests**
- Assume AI handles **edge cases** correctly (it often doesn't)
- Ask AI to invent **architectural decisions** that should come from the target profile

## Workflow Integration

```
┌─────────────────────────────────────────────┐
│  1. Human: Identify endpoint to migrate      │
│  2. AI: Analyze PHP code, explain logic      │
│  3. AI: Generate C# scaffold                 │
│  4. Human: Review, adjust architecture       │
│  5. AI: Generate test cases                  │
│  6. Human: Run tests, fix issues             │
│  7. AI: Assist with debugging                │
│  8. Human: Deploy through validation gates   │
└─────────────────────────────────────────────┘
```

## Recommended Tools

| Tool | Use Case |
|------|----------|
| GitHub Copilot | In-editor code completion and translation |
| ChatGPT / Claude | Code explanation, architecture discussions |
| Copilot CLI | Command-line assistance, script generation |
| GitHub Copilot Workspace | Multi-file migration tasks |

## Measuring AI Effectiveness

Track per migration:
- Time to first working endpoint (with vs. without AI)
- Number of bugs found in AI-generated code
- Test coverage achieved
- Developer satisfaction

## Deliverables

- [ ] AI usage guidelines documented for the team
- [ ] Code review checklist for AI-generated code
- [ ] Template prompts for common migration tasks
- [ ] Metrics tracking for AI-assisted vs. manual migration
