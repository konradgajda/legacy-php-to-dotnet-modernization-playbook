using System.Reflection;
using System.Xml.Linq;
using GoldenMigration.Api;
using Microsoft.AspNetCore.Mvc;

var violations = new List<string>();
var solutionRoot = FindSolutionRoot();

var allowedDependencies = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal)
{
    ["GoldenMigration.Api"] = [
        "GoldenMigration.Application",
        "GoldenMigration.Compatibility",
        "GoldenMigration.Contracts",
    ],
    ["GoldenMigration.Application"] = [
        "GoldenMigration.Contracts",
        "GoldenMigration.Domain",
    ],
    ["GoldenMigration.Compatibility"] = ["GoldenMigration.Contracts"],
    ["GoldenMigration.CompositionRoot"] = [
        "GoldenMigration.Api",
        "GoldenMigration.Application",
        "GoldenMigration.Compatibility",
        "GoldenMigration.Infrastructure.Integrations",
        "GoldenMigration.Infrastructure.Persistence",
    ],
    ["GoldenMigration.Contracts"] = [],
    ["GoldenMigration.Domain"] = [],
    ["GoldenMigration.Infrastructure.Integrations"] = ["GoldenMigration.Application"],
    ["GoldenMigration.Infrastructure.Persistence"] = [
        "GoldenMigration.Application",
        "GoldenMigration.Domain",
    ],
};

foreach (var project in Directory.EnumerateFiles(
             solutionRoot,
             "GoldenMigration.*.csproj",
             SearchOption.AllDirectories))
{
    var projectName = Path.GetFileNameWithoutExtension(project);
    if (!allowedDependencies.TryGetValue(projectName, out var allowed))
    {
        continue;
    }

    var document = XDocument.Load(project);
    var references = document
        .Descendants("ProjectReference")
        .Select(element => element.Attribute("Include")?.Value)
        .Where(value => value is not null)
        .Select(value => Path.GetFileNameWithoutExtension(value!))
        .ToHashSet(StringComparer.Ordinal);

    foreach (var dependency in references.Except(allowed))
    {
        violations.Add($"{projectName} has forbidden project dependency {dependency}.");
    }
}

var controllers = typeof(UsersController).Assembly
    .GetTypes()
    .Where(type => !type.IsAbstract && typeof(ControllerBase).IsAssignableFrom(type));

foreach (var controller in controllers)
{
    foreach (var parameter in controller
                 .GetConstructors()
                 .SelectMany(constructor => constructor.GetParameters()))
    {
        var assemblyName = parameter.ParameterType.Assembly.GetName().Name ?? string.Empty;
        if (assemblyName.Contains("Infrastructure", StringComparison.Ordinal)
            || parameter.ParameterType.Name.Contains("DbContext", StringComparison.Ordinal))
        {
            violations.Add(
                $"{controller.Name} constructor depends on forbidden type {parameter.ParameterType}.");
        }
    }

    foreach (var method in controller.GetMethods(
                 BindingFlags.Instance | BindingFlags.Public | BindingFlags.DeclaredOnly))
    {
        AssertTransportType(method.ReturnType, $"{controller.Name}.{method.Name} return type");
        foreach (var parameter in method.GetParameters())
        {
            AssertTransportType(
                parameter.ParameterType,
                $"{controller.Name}.{method.Name} parameter {parameter.Name}");
        }
    }
}

if (violations.Count > 0)
{
    Console.Error.WriteLine("Architecture validation failed:");
    foreach (var violation in violations)
    {
        Console.Error.WriteLine($"- {violation}");
    }

    return 1;
}

Console.WriteLine("Architecture validation passed.");
return 0;

void AssertTransportType(Type type, string location)
{
    var inspectedType = type.IsByRef ? type.GetElementType()! : type;
    var assemblyName = inspectedType.Assembly.GetName().Name ?? string.Empty;
    if (assemblyName.Contains("Infrastructure", StringComparison.Ordinal)
        || assemblyName == "GoldenMigration.Domain")
    {
        violations.Add($"{location} exposes forbidden type {inspectedType}.");
    }

    if (inspectedType.IsGenericType)
    {
        foreach (var argument in inspectedType.GetGenericArguments())
        {
            AssertTransportType(argument, location);
        }
    }
}

string FindSolutionRoot()
{
    DirectoryInfo? current = new(AppContext.BaseDirectory);
    while (current is not null)
    {
        if (File.Exists(Path.Combine(current.FullName, "Directory.Build.props")))
        {
            return current.FullName;
        }

        current = current.Parent;
    }

    throw new DirectoryNotFoundException("Could not locate the golden solution root.");
}