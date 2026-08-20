namespace GoldenMigration.Contracts;

public sealed record UserResponse(int Id, string Name, string Email);

public sealed record PagedResponse<T>(
    IReadOnlyList<T> Data,
    int Total,
    int Page,
    int PerPage);
