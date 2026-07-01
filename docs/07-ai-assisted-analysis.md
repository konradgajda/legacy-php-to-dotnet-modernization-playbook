# Phase 7: AI-Assisted Analysis & Code Translation

## Overview

AI tools can significantly accelerate the migration process, but they are **accelerators, not replacements** for engineering judgment. Use them for analysis, translation scaffolding, and test generation.

## AI-Assisted Workflow

```mermaid
flowchart TD
    A[Select PHP Endpoint] --> B[AI: Analyze & Explain Logic]
    B --> C[AI: Generate C# Scaffold]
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

    style A fill:#e3f2fd
    style B fill:#e1bee7
    style C fill:#e1bee7
    style D fill:#c8e6c9
    style F fill:#e1bee7
    style H fill:#c8e6c9
    style K fill:#e1bee7
    style L fill:#c8e6c9
    style N fill:#c8e6c9
```

> 🟣 Purple = AI-assisted steps | 🟢 Green = Human-driven steps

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

**AI-Generated Output (C#) — requires review:**
```csharp
[HttpGet("active")]
public async Task<ActionResult<PagedResponse<UserDto>>> GetActiveUsers(
    [FromQuery] int page = 1,
    [FromQuery] int perPage = 20)
{
    var query = _context.Users
        .Where(u => u.IsActive)
        .OrderByDescending(u => u.CreatedAt);

    var total = await query.CountAsync();
    var users = await query
        .Skip((page - 1) * perPage)
        .Take(perPage)
        .Select(u => new UserDto(u.Id, u.Name, u.Email))
        .ToListAsync();

    return Ok(new PagedResponse<UserDto>(users, page, perPage, total));
}
```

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
- Let AI make **architectural decisions** (those are human decisions)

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
