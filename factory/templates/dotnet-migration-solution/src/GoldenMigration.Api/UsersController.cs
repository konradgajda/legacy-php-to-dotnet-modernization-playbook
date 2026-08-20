using GoldenMigration.Application;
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
        var response = await getActiveUsers.ExecuteAsync(
            page,
            perPage,
            cancellationToken);
        return Ok(response);
    }
}
