using GoldenMigration.Contracts;
using GoldenMigration.Domain;

namespace GoldenMigration.Application;

public interface IGetActiveUsers
{
    Task<PagedResponse<UserResponse>> ExecuteAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken);
}

public interface IActiveUserReader
{
    Task<(IReadOnlyList<User> Items, int Total)> ReadAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken);
}

public sealed class GetActiveUsers(IActiveUserReader reader) : IGetActiveUsers
{
    public async Task<PagedResponse<UserResponse>> ExecuteAsync(
        int page,
        int perPage,
        CancellationToken cancellationToken)
    {
        int normalizedPage = Math.Max(page, 1);
        int normalizedPerPage = Math.Clamp(perPage, 1, 100);
        var result = await reader.ReadAsync(
            normalizedPage,
            normalizedPerPage,
            cancellationToken);
        var users = result.Items
            .Select(user => new UserResponse(user.Id, user.Name, user.Email))
            .ToList();

        return new PagedResponse<UserResponse>(
            users,
            result.Total,
            normalizedPage,
            normalizedPerPage);
    }
}
