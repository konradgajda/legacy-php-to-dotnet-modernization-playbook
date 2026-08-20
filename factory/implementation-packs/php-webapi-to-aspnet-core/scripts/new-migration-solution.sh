#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 <SolutionName> [output-directory] [target-framework] [components]" >&2
  echo "Example: $0 Railway ./railway-api net10.0 Api,Contracts,Application,Infrastructure.Persistence" >&2
}

if [[ $# -lt 1 || $# -gt 4 ]]; then
  usage
  exit 2
fi

solution_name="$1"
output_directory="${2:-./$solution_name}"
target_framework="${3:-net10.0}"
component_csv="${4:-Api,Contracts,Application,Domain,Infrastructure.Persistence,Infrastructure.Integrations,Compatibility}"
factory_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
playbook_root="$(cd "$factory_root/../../.." && pwd)"

declare -A selected_components=()
IFS=',' read -ra requested_components <<< "$component_csv"
for component in "${requested_components[@]}"; do
  case "$component" in
    Api|Contracts|Application|Domain|Infrastructure.Persistence|Infrastructure.Integrations|Compatibility)
      selected_components["$component"]=1
      ;;
    *)
      echo "Unknown reference-profile component: $component" >&2
      exit 2
      ;;
  esac
done

for required_component in Api Contracts Application; do
  if [[ -z "${selected_components[$required_component]:-}" ]]; then
    echo "The ASP.NET Core Web API reference profile requires component: $required_component" >&2
    exit 2
  fi
done

if [[ ! "$solution_name" =~ ^[A-Za-z][A-Za-z0-9.]*$ ]]; then
  echo "SolutionName must start with a letter and contain only letters, digits, and periods." >&2
  exit 2
fi

if [[ -d "$output_directory" && -n "$(find "$output_directory" -mindepth 1 -print -quit)" ]]; then
  echo "Output directory is not empty: $output_directory" >&2
  exit 2
fi

mkdir -p "$output_directory"
cd "$output_directory"

dotnet new sln --format sln -n "$solution_name"

dotnet new webapi -n "$solution_name.Api" -o "src/$solution_name.Api" -f "$target_framework" --use-controllers --no-openapi --no-restore
dotnet new classlib -n "$solution_name.Contracts" -o "src/$solution_name.Contracts" -f "$target_framework" --no-restore
dotnet new classlib -n "$solution_name.Application" -o "src/$solution_name.Application" -f "$target_framework" --no-restore

for component in Domain Infrastructure.Persistence Infrastructure.Integrations Compatibility; do
  if [[ -n "${selected_components[$component]:-}" ]]; then
    dotnet new classlib -n "$solution_name.$component" -o "src/$solution_name.$component" -f "$target_framework" --no-restore
  fi
done

dotnet new xunit -n "$solution_name.Tests.Unit" -o "tests/$solution_name.Tests.Unit" -f "$target_framework" --no-restore
dotnet new xunit -n "$solution_name.Tests.Architecture" -o "tests/$solution_name.Tests.Architecture" -f "$target_framework" --no-restore
dotnet new xunit -n "$solution_name.Tests.Integration" -o "tests/$solution_name.Tests.Integration" -f "$target_framework" --no-restore
dotnet new xunit -n "$solution_name.Tests.Contract" -o "tests/$solution_name.Tests.Contract" -f "$target_framework" --no-restore

dotnet sln "$solution_name.sln" add src/**/*.csproj tests/**/*.csproj

add_component_references() {
  local project_component="$1"
  shift
  local references=()
  for referenced_component in "$@"; do
    if [[ -n "${selected_components[$referenced_component]:-}" ]]; then
      references+=("src/$solution_name.$referenced_component/$solution_name.$referenced_component.csproj")
    fi
  done
  if [[ ${#references[@]} -gt 0 ]]; then
    dotnet add "src/$solution_name.$project_component/$solution_name.$project_component.csproj" reference "${references[@]}"
  fi
}

add_test_references() {
  local test_name="$1"
  shift
  local references=()
  for referenced_component in "$@"; do
    if [[ -n "${selected_components[$referenced_component]:-}" ]]; then
      references+=("src/$solution_name.$referenced_component/$solution_name.$referenced_component.csproj")
    fi
  done
  if [[ ${#references[@]} -gt 0 ]]; then
    dotnet add "tests/$solution_name.Tests.$test_name/$solution_name.Tests.$test_name.csproj" reference "${references[@]}"
  fi
}

add_component_references Application Domain

if [[ -n "${selected_components[Infrastructure.Persistence]:-}" ]]; then
  add_component_references Infrastructure.Persistence Application Domain
fi

if [[ -n "${selected_components[Infrastructure.Integrations]:-}" ]]; then
  add_component_references Infrastructure.Integrations Application Domain
fi

if [[ -n "${selected_components[Compatibility]:-}" ]]; then
  add_component_references Compatibility Application Contracts
fi

add_component_references Api Application Contracts Compatibility Infrastructure.Persistence Infrastructure.Integrations

add_test_references Unit Application Domain
dotnet add "tests/$solution_name.Tests.Architecture/$solution_name.Tests.Architecture.csproj" reference src/**/*.csproj
add_test_references Integration Api Infrastructure.Persistence Infrastructure.Integrations
add_test_references Contract Api Contracts

find src tests \( \
  -name Class1.cs \
  -o -name UnitTest1.cs \
  -o -name WeatherForecast.cs \
  -o -name WeatherForecastController.cs \
\) -delete

mkdir -p .github/agents .github/skills docs profiles schemas scripts templates
cp "$factory_root/target-controls/AGENTS.md" AGENTS.md
cp "$factory_root/target-controls/.github/copilot-instructions.md" .github/copilot-instructions.md
cp -R "$factory_root/target-controls/.github/agents/." .github/agents/ 2>/dev/null || true
cp -R "$factory_root/target-controls/.github/skills/." .github/skills/ 2>/dev/null || true
cp -R "$factory_root/docs/." docs/
cp -R "$factory_root/profiles/." profiles/
cp -R "$factory_root/schemas/." schemas/
cp "$playbook_root/scripts/validate_publication.py" scripts/validate_publication.py
cp "$factory_root/scripts/"*.py scripts/
cp "$factory_root/scripts/"*.sh scripts/
cp -R "$factory_root/templates/." templates/
chmod +x scripts/*.py scripts/*.sh

dotnet restore "$solution_name.sln"

echo
echo "Created $solution_name in $(pwd)"
echo "Generated from an approved legacy analysis, architecture decision, and implementation plan."