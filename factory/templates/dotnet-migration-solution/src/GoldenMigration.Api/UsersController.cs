using GoldenMigration.Application;
using GoldenMigration.Compatibility;
using GoldenMigration.Contracts;
using Microsoft.AspNetCore.Mvc;

namespace GoldenMigration.Api;

[ApiController]
[Route("api/users")]
public sealed class UsersController(IGetActiveUsers getActiveUsers) : ControllerBase
{
    [HttpGet("active")]
    public async Task<ActionResult<PagedResponse<UserResponse>>> GetActiveUsersAsync(
        [FromQuery] int page = 1,
        [FromQuery(Name = "per_page")] int perPage = 20,
        CancellationToken cancellationToken = default)
    {
        var normalized = LegacyPaging.Normalize(page, perPage);
        var response = await getActiveUsers.ExecuteAsync(
            normalized.Page,
            normalized.PerPage,
            cancellationToken);
        return Ok(new PagedResponse<UserResponse>(
            response.Items.Select(user => new UserResponse(user.Id, user.Name, user.Email)).ToList(),
            response.Total,
            response.Page,
            response.PerPage));
    }
}
