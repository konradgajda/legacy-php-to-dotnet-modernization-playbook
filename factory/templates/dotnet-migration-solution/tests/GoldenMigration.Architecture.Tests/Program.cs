using System.Reflection;
using System.Text.RegularExpressions;
using System.Xml.Linq;
using GoldenMigration.Api;
using GoldenMigration.Compatibility;
using Microsoft.AspNetCore.Mvc;

var violations = new List<string>();
var solutionRoot = FindSolutionRoot();

var profilePath = Path.GetFullPath(Path.Combine(
    solutionRoot,
    "..",
    "..",
    "profiles",
    "aspnet-migration-v1",
    "target-profile.yaml"));
var allowedDependencies = LoadAllowedDependencies(profilePath);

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
        .Select(value => Path.GetFileNameWithoutExtension(value!.Replace('\\', '/')))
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
            || parameter.ParameterType.Name.Contains("DbContext", StringComparison.Ordinal)
            || Regex.IsMatch(
                parameter.ParameterType.Name,
                @"(?:Repository|Reader|Writer|Store|Gateway|Client)$",
                RegexOptions.CultureInvariant))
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

var normalizedPaging = LegacyPaging.Normalize(0, 500);
if (normalizedPaging != (1, 100)
    || string.IsNullOrWhiteSpace(LegacyPaging.MigrationId)
    || string.IsNullOrWhiteSpace(LegacyPaging.Owner)
    || string.IsNullOrWhiteSpace(LegacyPaging.RemovalCriterion))
{
    violations.Add("LegacyPaging compatibility behavior or removal metadata is incomplete.");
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
    InspectTransportType(type, location, []);
}

void InspectTransportType(Type type, string location, HashSet<Type> visited)
{
    var inspectedType = type.IsByRef ? type.GetElementType()! : type;
    if (!visited.Add(inspectedType))
    {
        return;
    }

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
            InspectTransportType(argument, location, visited);
        }
    }

    if (assemblyName == "GoldenMigration.Contracts")
    {
        foreach (var property in inspectedType.GetProperties(BindingFlags.Instance | BindingFlags.Public))
        {
            InspectTransportType(property.PropertyType, $"{location}.{property.Name}", visited);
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

Dictionary<string, HashSet<string>> LoadAllowedDependencies(string path)
{
    if (!File.Exists(path))
    {
        throw new FileNotFoundException("Target profile not found.", path);
    }

    var result = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
    string? currentProject = null;
    var readingDependencies = false;
    var insideProjects = false;

    foreach (var line in File.ReadLines(path))
    {
        if (line == "projects:")
        {
            insideProjects = true;
            continue;
        }

        if (insideProjects && line.Length > 0 && !char.IsWhiteSpace(line[0]))
        {
            break;
        }

        if (!insideProjects)
        {
            continue;
        }

        var projectMatch = Regex.Match(line, @"^  - name:\s*(?<name>\S+)\s*$");
        if (projectMatch.Success)
        {
            currentProject = $"GoldenMigration.{projectMatch.Groups["name"].Value}";
            result[currentProject] = new HashSet<string>(StringComparer.Ordinal);
            readingDependencies = false;
            continue;
        }

        if (line.StartsWith("    allowed_project_dependencies:", StringComparison.Ordinal))
        {
            readingDependencies = !line.TrimEnd().EndsWith("[]", StringComparison.Ordinal);
            continue;
        }

        if (readingDependencies && currentProject is not null)
        {
            var dependencyMatch = Regex.Match(line, @"^      -\s*(?<name>\S+)\s*$");
            if (dependencyMatch.Success)
            {
                result[currentProject].Add(
                    $"GoldenMigration.{dependencyMatch.Groups["name"].Value}");
            }
            else if (!string.IsNullOrWhiteSpace(line))
            {
                readingDependencies = false;
            }
        }
    }

    if (result.Count == 0)
    {
        throw new InvalidDataException($"No project dependency rules found in {path}.");
    }

    return result;
}
