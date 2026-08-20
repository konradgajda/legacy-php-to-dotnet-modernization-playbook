using GoldenMigration.Application;
using GoldenMigration.Domain;

namespace GoldenMigration.Infrastructure.Persistence;

public sealed class ActiveUserReader : IActiveUserReader
{
    private static readonly IReadOnlyList<User> Users =
    [
        new(1, "Ada", "ada@example.com", true, DateTimeOffset.UnixEpoch),
        new(2, "Grace", "grace@example.com", true, DateTimeOffset.UnixEpoch),
    ];

    public Task<(IReadOnlyList<User> Items, int Total)> ReadAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        var activeUsers = Users
            .Where(user => user.IsActive)
            .OrderByDescending(user => user.CreatedAt)
            .ThenBy(user => user.Id)
            .ToList();
        IReadOnlyList<User> pageItems = activeUsers
            .Skip((page - 1) * perPage)
            .Take(perPage)
            .ToList();

        return Task.FromResult((pageItems, activeUsers.Count));
    }
}
