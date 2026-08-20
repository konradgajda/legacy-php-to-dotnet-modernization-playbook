# Phase 3A: Layer-by-Layer Migration Strategy

> **Reference profile:** The PHP, C#, EF Core, controller, service, and repository examples illustrate one source/target pair. Other profiles may use different frameworks and architectural vocabulary while retaining explicit responsibilities, dependency direction, behavioral evidence, and executable validation.

## Overview

This is the practical execution strategy for migrating a legacy PHP Web API that follows a layered architecture:

```mermaid
flowchart TD
    subgraph "Step 0: Understand"
        S0[Scan Full Repository]
        S0 --> Context[Global Context Map]
    end

    subgraph "Step 1: Controllers + DTOs"
        C1[Recreate Controllers]
        C2[Define Endpoint Routes]
        C3[Create Request/Response DTOs]
    end

    subgraph "Step 2: Data Access Layer"
        D1[Map DB Schema]
        D2[Create EF Core Entities]
        D3[Build DbContext]
        D4[Write Repositories]
    end

    subgraph "Step 3: Business Layer"
        B1[Port Business Logic]
        B2[Wire Services to EF]
        B3[Connect Controllers to Services]
    end

    Context --> C1
    C1 --> C2 --> C3
    C3 --> D1 --> D2 --> D3 --> D4
    D4 --> B1 --> B2 --> B3

```

---

## Step 0: Repository Scan & Global Context

Before writing any .NET code, build a **mental model** of the entire PHP application.

### What to Scan For

```mermaid
flowchart LR
    Repo[PHP Repository] --> Structure[Folder Structure]
    Repo --> Routes[Route Definitions]
    Repo --> Models[Data Models / Entities]
    Repo --> DB[Database Queries / ORM Usage]
    Repo --> Config[Configuration & Environment]
    Repo --> Deps[Dependencies / Composer]

    Structure --> Map[Global Context Map]
    Routes --> Map
    Models --> Map
    DB --> Map
    Config --> Map
    Deps --> Map
```

### Scan Checklist

| Area | What to Document | How to Find |
|------|------------------|-------------|
| **Folder structure** | Top-level layout, naming conventions | `tree` or directory listing |
| **Routes/Endpoints** | All HTTP methods + paths | Route files, `php artisan route:list`, or grep for `@Route`, `$app->get()` |
| **Controllers** | Class names, methods, dependencies | Files in `Controllers/`, `Http/Controllers/` |
| **DTOs / Models** | Request/Response shapes | Files in `Models/`, `Entities/`, `DTO/` |
| **Business logic** | Services, helpers, domain rules | Files in `Services/`, `Logic/`, `Domain/` |
| **Data access** | Repositories, queries, raw SQL | Files in `Repository/`, `DAL/`, grep for `SELECT`, `INSERT` |
| **Database schema** | Tables, columns, relationships | Migration files, SQL dumps, or connect to DB |
| **Config** | Environment vars, feature flags | `.env`, `config/` folder |
| **External calls** | APIs consumed, webhooks sent | grep for `curl`, `Guzzle`, `Http::` |
| **Auth** | How users authenticate | Middleware, guards, token handling |
| **Cron / Background** | Scheduled tasks, queue handlers | Cron configs, `Commands/`, queue workers |

### Output: Global Context Document

Produce a single document per application:

```markdown
# App: [Name] — Global Context

## Architecture
- Pattern: MVC / Layered / Custom
- Framework: Laravel 8 / Symfony 5 / None
- PHP Version: 7.4

## Layers Identified
- Controllers: /app/Http/Controllers/ (12 files)
- Services: /app/Services/ (8 files)  
- Repositories: /app/Repositories/ (6 files)
- Models: /app/Models/ (15 files)

## Database
- Type: MySQL 8.0
- Tables: 23
- Key relationships: [list foreign keys]

## Endpoints: 47 total
- GET: 28 | POST: 12 | PUT: 5 | DELETE: 2

## External Dependencies
- Payment: Stripe SDK
- Email: SendGrid
- Storage: AWS S3

## Authentication
- JWT tokens (custom implementation)
- Roles: admin, user, readonly
```

---

## Step 1: Recreate Controllers & DTOs

### Philosophy

> Recreate the **contract** first (routes, request/response shapes). The controllers start as empty shells that will later delegate to the business layer.

### 1.1 Map PHP Controllers → .NET Controllers

```mermaid
flowchart LR
    subgraph "PHP (Source)"
        PC[UserController.php]
        PC --> |"getAll()"| E1["GET /api/users"]
        PC --> |"getById($id)"| E2["GET /api/users/{id}"]
        PC --> |"create(Request)"| E3["POST /api/users"]
        PC --> |"update($id, Request)"| E4["PUT /api/users/{id}"]
        PC --> |"delete($id)"| E5["DELETE /api/users/{id}"]
    end

    subgraph ".NET (Target)"
        NC[UsersController.cs]
        NC --> |"GetAll()"| N1["GET /api/users"]
        NC --> |"GetById(int id)"| N2["GET /api/users/{id}"]
        NC --> |"Create(CreateUserDto)"| N3["POST /api/users"]
        NC --> |"Update(int id, UpdateUserDto)"| N4["PUT /api/users/{id}"]
        NC --> |"Delete(int id)"| N5["DELETE /api/users/{id}"]
    end

    E1 -.-> N1
    E2 -.-> N2
    E3 -.-> N3
    E4 -.-> N4
    E5 -.-> N5
```

### 1.2 Create DTOs from PHP Request/Response Shapes

**PHP (input — often loose arrays):**
```php
// Request body parsed from JSON
$data = $request->validate([
    'name' => 'required|string|max:255',
    'email' => 'required|email|unique:users',
    'role' => 'in:admin,user,readonly',
]);

// Response returned
return response()->json([
    'id' => $user->id,
    'name' => $user->name,
    'email' => $user->email,
    'role' => $user->role,
    'created_at' => $user->created_at->toISOString(),
]);
```

**C# (strongly typed DTOs):**
```csharp
// Request DTO
public record CreateUserRequest(
    [Required, MaxLength(255)] string Name,
    [Required, EmailAddress] string Email,
    [AllowedValues("admin", "user", "readonly")] string? Role = "user"
);

// Response DTO
public record UserResponse(
    int Id,
    string Name,
    string Email,
    string Role,
    DateTimeOffset CreatedAt
);
```

### 1.3 Controller Shell (Before Business Layer)

```csharp
[ApiController]
[Route("api/[controller]")]
public class UsersController : ControllerBase
{
    private readonly IUserService _userService;

    public UsersController(IUserService userService)
        => _userService = userService;

    [HttpGet]
    public async Task<ActionResult<PagedResponse<UserResponse>>> GetAll(
        [FromQuery] int page = 1,
        [FromQuery] int pageSize = 20)
    {
        var result = await _userService.GetAllAsync(page, pageSize);
        return Ok(result);
    }

    [HttpGet("{id:int}")]
    public async Task<ActionResult<UserResponse>> GetById(int id)
    {
        var user = await _userService.GetByIdAsync(id);
        return user is null ? NotFound() : Ok(user);
    }

    [HttpPost]
    public async Task<ActionResult<UserResponse>> Create(CreateUserRequest request)
    {
        var created = await _userService.CreateAsync(request);
        return CreatedAtAction(nameof(GetById), new { id = created.Id }, created);
    }

    [HttpPut("{id:int}")]
    public async Task<ActionResult<UserResponse>> Update(int id, UpdateUserRequest request)
    {
        var updated = await _userService.UpdateAsync(id, request);
        return updated is null ? NotFound() : Ok(updated);
    }

    [HttpDelete("{id:int}")]
    public async Task<IActionResult> Delete(int id)
    {
        var success = await _userService.DeleteAsync(id);
        return success ? NoContent() : NotFound();
    }
}
```

---

## Step 2: Convert PHP DAL → Entity Framework Core

### 2.1 Map Database Schema to EF Entities

```mermaid
flowchart TD
    subgraph "PHP DAL"
        Q1["$db->query('SELECT * FROM users WHERE ...')"]
        Q2["User::where('active', 1)->get()"]
        Q3["DB::table('orders')->join('users'...)"]
    end

    subgraph "EF Core"
        E1["DbContext + DbSet&lt;User&gt;"]
        E2["_context.Users.Where(u => u.Active)"]
        E3["_context.Orders.Include(o => o.User)"]
    end

    Q1 --> E1
    Q2 --> E2
    Q3 --> E3

    subgraph "Migration Path"
        M1[Read PHP Model / Schema]
        M2[Create C# Entity Class]
        M3[Configure in DbContext]
        M4[Add EF Migration]
        M5[Validate against existing DB]
    end

    M1 --> M2 --> M3 --> M4 --> M5
```

### 2.2 PHP Model → EF Entity

**PHP (Eloquent Model):**
```php
class User extends Model
{
    protected $table = 'users';
    protected $fillable = ['name', 'email', 'role', 'is_active'];
    protected $casts = ['is_active' => 'boolean', 'created_at' => 'datetime'];

    public function orders()
    {
        return $this->hasMany(Order::class);
    }
}
```

**C# (EF Core Entity):**
```csharp
public class User
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public string Email { get; set; } = string.Empty;
    public string Role { get; set; } = "user";
    public bool IsActive { get; set; }
    public DateTimeOffset CreatedAt { get; set; }
    public DateTimeOffset? UpdatedAt { get; set; }

    // Navigation property
    public ICollection<Order> Orders { get; set; } = new List<Order>();
}
```

### 2.3 DbContext Configuration

```csharp
public class AppDbContext : DbContext
{
    public DbSet<User> Users => Set<User>();
    public DbSet<Order> Orders => Set<Order>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<User>(entity =>
        {
            entity.ToTable("users"); // Match existing PHP table name
            entity.Property(e => e.Name).HasMaxLength(255).IsRequired();
            entity.Property(e => e.Email).HasMaxLength(255).IsRequired();
            entity.HasIndex(e => e.Email).IsUnique();
            entity.Property(e => e.IsActive).HasColumnName("is_active");
            entity.Property(e => e.CreatedAt).HasColumnName("created_at");
            entity.Property(e => e.UpdatedAt).HasColumnName("updated_at");
        });

        modelBuilder.Entity<User>()
            .HasMany(u => u.Orders)
            .WithOne(o => o.User)
            .HasForeignKey(o => o.UserId);
    }
}
```

### 2.4 DAL Pattern: Repository (Optional)

Select the data-access pattern in the target profile. Do not mirror a legacy repository automatically: EF Core already provides repository and unit-of-work behavior, while explicit repositories can be useful when they protect aggregate boundaries, isolate a specialized query mechanism, or form an application port. Avoid generic CRUD repositories that only rename `DbSet` operations.

If the target profile requires an explicit repository, keep the interface in the application boundary and the EF Core implementation in `Infrastructure.Persistence`:

```csharp
public interface IUserRepository
{
    Task<User?> GetByIdAsync(int id, CancellationToken cancellationToken);
    Task<(List<User> Items, int Total)> GetPagedAsync(
        int page,
        int pageSize,
        CancellationToken cancellationToken);
    Task<User> AddAsync(User user, CancellationToken cancellationToken);
    Task UpdateAsync(User user, CancellationToken cancellationToken);
    Task<bool> DeleteAsync(int id, CancellationToken cancellationToken);
}

public class UserRepository : IUserRepository
{
    private readonly AppDbContext _context;

    public UserRepository(AppDbContext context) => _context = context;

    public async Task<User?> GetByIdAsync(int id, CancellationToken cancellationToken)
        => await _context.Users.FindAsync([id], cancellationToken);

    public async Task<(List<User> Items, int Total)> GetPagedAsync(
        int page,
        int pageSize,
        CancellationToken cancellationToken)
    {
        var total = await _context.Users.CountAsync(cancellationToken);
        var items = await _context.Users
            .OrderByDescending(u => u.CreatedAt)
            .Skip((page - 1) * pageSize)
            .Take(pageSize)
            .ToListAsync(cancellationToken);

        return (items, total);
    }

    public async Task<User> AddAsync(User user, CancellationToken cancellationToken)
    {
        _context.Users.Add(user);
        await _context.SaveChangesAsync(cancellationToken);
        return user;
    }

    public async Task UpdateAsync(User user, CancellationToken cancellationToken)
    {
        _context.Users.Update(user);
        await _context.SaveChangesAsync(cancellationToken);
    }

    public async Task<bool> DeleteAsync(int id, CancellationToken cancellationToken)
    {
        var user = await _context.Users.FindAsync([id], cancellationToken);
        if (user is null) return false;
        _context.Users.Remove(user);
        await _context.SaveChangesAsync(cancellationToken);
        return true;
    }
}
```

### 2.5 Key EF Considerations When Migrating from PHP

| PHP Pattern | EF Core Approach |
|-------------|-----------------|
| Raw SQL queries | Use `FromSqlRaw()` initially, refactor to LINQ later |
| Eloquent scopes | Extension methods on `IQueryable<T>` |
| Soft deletes (`deleted_at`) | Global query filter: `entity.HasQueryFilter(e => e.DeletedAt == null)` |
| JSON columns | Map with `.HasColumnType("json")` and converters |
| Timestamps (auto `created_at/updated_at`) | Override `SaveChangesAsync()` or use interceptors |
| Eager loading (`with()`) | `.Include()` / `.ThenInclude()` |
| Existing DB (no migrations) | Use `dotnet ef dbcontext scaffold` to reverse-engineer |

---

## Step 3: Rebuild Business Layer

### 3.1 Service Layer Pattern

```mermaid
flowchart TD
    Controller[Controller] -->|calls| Service[Service / Business Logic]
    Service -->|reads/writes| Repository[Repository / DbContext]
    Repository -->|queries| DB[(Database)]

    Service -->|validates| Validator[Validation Rules]
    Service -->|maps| Mapper[Entity ↔ DTO Mapping]
    Service -->|calls| External[External Services]
```

### 3.2 Port Business Logic from PHP

**PHP Service:**
```php
class UserService
{
    public function createUser(array $data): User
    {
        // Business rule: email must be unique
        if (User::where('email', $data['email'])->exists()) {
            throw new DuplicateEmailException($data['email']);
        }

        // Business rule: default role assignment
        $data['role'] = $data['role'] ?? 'user';

        // Business rule: admin approval required for admin role
        if ($data['role'] === 'admin' && !auth()->user()->isSuperAdmin()) {
            throw new UnauthorizedException('Only super admins can create admins');
        }

        $user = User::create($data);

        // Side effect: send welcome email
        Mail::to($user->email)->send(new WelcomeMail($user));

        return $user;
    }
}
```

**C# Service:**
```csharp
public class UserService : IUserService
{
    private readonly IUserRepository _repository;
    private readonly IEmailService _emailService;
    private readonly ICurrentUser _currentUser;

    public UserService(
        IUserRepository repository,
        IEmailService emailService,
        ICurrentUser currentUser)
    {
        _repository = repository;
        _emailService = emailService;
        _currentUser = currentUser;
    }

    public async Task<UserResponse> CreateAsync(CreateUserRequest request)
    {
        // Business rule: email must be unique
        if (await _repository.EmailExistsAsync(request.Email))
            throw new ConflictException($"Email '{request.Email}' already exists");

        // Business rule: admin approval required for admin role
        if (request.Role == "admin" && !_currentUser.IsSuperAdmin)
            throw new ForbiddenException("Only super admins can create admins");

        var user = new User
        {
            Name = request.Name,
            Email = request.Email,
            Role = request.Role ?? "user",
            IsActive = true,
            CreatedAt = DateTimeOffset.UtcNow
        };

        await _repository.AddAsync(user);

        // Side effect: send welcome email
        await _emailService.SendWelcomeAsync(user.Email, user.Name);

        return MapToResponse(user);
    }

    private static UserResponse MapToResponse(User user) => new(
        user.Id, user.Name, user.Email, user.Role, user.CreatedAt);
}
```

### 3.3 Wiring It All Together (DI Registration)

```csharp
// Program.cs
builder.Services.AddDbContext<AppDbContext>(options =>
    options.UseMySql( // Same DB as PHP during migration
        builder.Configuration.GetConnectionString("Default"),
        ServerVersion.AutoDetect(builder.Configuration.GetConnectionString("Default"))));

builder.Services.AddScoped<IUserRepository, UserRepository>();
builder.Services.AddScoped<IUserService, UserService>();
builder.Services.AddScoped<IEmailService, EmailService>();
```

---

## Complete Layer Migration Sequence

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant Repo as PHP Repository
    participant NET as .NET Solution

    Note over Dev,NET: Step 0 — Scan & Understand
    Dev->>Repo: Scan folder structure
    Dev->>Repo: List all routes/endpoints
    Dev->>Repo: Identify models & DB schema
    Dev->>Repo: Map services & business rules
    Dev-->>Dev: Write Global Context Document

    Note over Dev,NET: Step 1 — Controllers & DTOs
    Dev->>Repo: Read controller methods + validation rules
    Dev->>NET: Create API Controllers (shells)
    Dev->>NET: Define Request/Response DTOs
    Dev->>NET: Add route attributes matching PHP paths

    Note over Dev,NET: Step 2 — Data Access Layer
    Dev->>Repo: Read DB schema + queries
    Dev->>NET: Create EF Entity classes
    Dev->>NET: Configure DbContext (map to existing tables)
    Dev->>NET: Build Repository classes
    Dev->>NET: Validate against live DB

    Note over Dev,NET: Step 3 — Business Layer
    Dev->>Repo: Read service classes + business rules
    Dev->>NET: Create Service interfaces
    Dev->>NET: Implement business logic in C#
    Dev->>NET: Wire services to repositories (DI)
    Dev->>NET: Connect controllers to services
    Dev->>NET: Run contract tests against PHP
```

---

## Tips for This Approach

1. **Don't skip Step 0** — Understanding the full context prevents surprises later
2. **Controllers stay thin** — No business logic in controllers, only HTTP concerns
3. **DTOs ≠ Entities** — Keep them separate; DTOs are your API contract, entities are your DB model
4. **Match the existing DB exactly** — Use `HasColumnName()` to map C# naming to PHP/DB naming
5. **One controller at a time** — Don't try to port all controllers before connecting the layers
6. **Use `scaffold` for existing DBs** — `dotnet ef dbcontext scaffold` gives you entities from the live schema
7. **Test each layer independently** — Unit test services with mocked repos, integration test repos against a test DB
