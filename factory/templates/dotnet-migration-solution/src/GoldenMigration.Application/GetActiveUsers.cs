using GoldenMigration.Domain;

namespace GoldenMigration.Application;

public interface IGetActiveUsers
{
    Task<PagedActiveUsers> ExecuteAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken);
}

public sealed record ActiveUserResult(int Id, string Name, string Email);

public sealed record PagedActiveUsers(
    IReadOnlyList<ActiveUserResult> Items,
    int Total,
    int Page,
    int PerPage);

public interface IActiveUserReader
{
    Task<(IReadOnlyList<User> Items, int Total)> ReadAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken);
}

public sealed class GetActiveUsers(IActiveUserReader reader) : IGetActiveUsers
{
    public async Task<PagedActiveUsers> ExecuteAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken)
    {
        var result = await reader.ReadAsync(
            page,
            perPage,
            cancellationToken);
        var users = result.Items
            .Select(user => new ActiveUserResult(user.Id, user.Name, user.Email))
            .ToList();

        return new PagedActiveUsers(
            users,
            result.Total,
            page,
            perPage);
    }
}
