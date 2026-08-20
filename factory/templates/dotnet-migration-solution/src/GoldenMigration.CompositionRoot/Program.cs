using GoldenMigration.Api;
using GoldenMigration.Application;
using GoldenMigration.Infrastructure.Persistence;

var builder = WebApplication.CreateBuilder(args);

builder.Services
    .AddControllers()
    .AddApplicationPart(typeof(UsersController).Assembly);
builder.Services.AddScoped<IGetActiveUsers, GetActiveUsers>();
builder.Services.AddScoped<IActiveUserReader, ActiveUserReader>();

var app = builder.Build();
app.MapControllers();
app.Run();
