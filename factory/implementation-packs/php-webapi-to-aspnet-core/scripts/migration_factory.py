#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


FACTORY_ROOT = Path(__file__).resolve().parent.parent
PLAYBOOK_ROOT = FACTORY_ROOT.parents[2]
TARGET_CONTROLS_ROOT = FACTORY_ROOT / "target-controls"
SECRET_KEY_PATTERN = re.compile(r"password|passwd|secret|token|credential|api[-_]?key", re.IGNORECASE)
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class InputError(ValueError):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise InputError(f"Input file does not exist: {path}") from error
    except json.JSONDecodeError as error:
        raise InputError(f"Invalid JSON in {path}: {error}") from error

    if not isinstance(value, dict):
        raise InputError("Migration input must be a JSON object.")
    return value


def require_string(container: dict[str, Any], key: str) -> str:
    value = container.get(key)
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"'{key}' must be a non-empty string.")
    return value


def reject_embedded_secrets(value: Any, path: str = "input") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if SECRET_KEY_PATTERN.search(str(key)):
                raise InputError(
                    f"Embedded secret-like field is forbidden at {path}.{key}; use environment variable prefixes."
                )
            reject_embedded_secrets(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_embedded_secrets(child, f"{path}[{index}]")


def validate_local_url(label: str, value: Any) -> None:
    if not isinstance(value, str):
        raise InputError(f"'{label}.baseUrl' must be a URL string.")
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in LOCAL_HOSTS:
        raise InputError(f"'{label}.baseUrl' must target localhost for this local-only factory: {value}")


def validate_command(label: str, value: Any, required: bool = False) -> None:
    if value is None or value == []:
        if required:
            raise InputError(f"'{label}' must be a non-empty string array.")
        return
    if not isinstance(value, list) or not value or not all(isinstance(part, str) and part for part in value):
        raise InputError(f"'{label}' must be a non-empty string array.")


def validate_input(data: dict[str, Any], check_paths: bool = True) -> None:
    reject_embedded_secrets(data)

    if data.get("schemaVersion") != 1:
        raise InputError("'schemaVersion' must be 1.")

    migration_id = require_string(data, "migrationId")
    if not re.fullmatch(r"[a-z][a-z0-9-]+", migration_id):
        raise InputError("'migrationId' must use lowercase letters, digits, and hyphens.")

    solution_name = require_string(data, "solutionName")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9.]+", solution_name):
        raise InputError("'solutionName' must start with a letter and contain letters, digits, or periods.")

    legacy_repository = Path(require_string(data, "legacyRepository")).expanduser()
    target_repository = Path(require_string(data, "targetRepository")).expanduser()
    if not legacy_repository.is_absolute() or not target_repository.is_absolute():
        raise InputError("Repository paths must be absolute for unattended execution.")
    if legacy_repository.resolve() == target_repository.resolve():
        raise InputError("Legacy and target repositories must be different directories.")
    if check_paths and not legacy_repository.is_dir():
        raise InputError(f"Legacy repository does not exist: {legacy_repository}")
    if check_paths and not target_repository.exists() and not target_repository.parent.is_dir():
        raise InputError(f"Target repository parent does not exist: {target_repository.parent}")

    safety = data.get("safety")
    if not isinstance(safety, dict) or safety.get("localOnly") is not True:
        raise InputError("'safety.localOnly' must be true.")
    if not isinstance(safety.get("allowDatabaseWrites"), bool):
        raise InputError("'safety.allowDatabaseWrites' must be true or false.")
    if safety.get("restoreAfterWriteScenarios") is not True:
        raise InputError("'safety.restoreAfterWriteScenarios' must be true.")

    for api_name in ("legacyApi", "targetApi"):
        api = data.get(api_name)
        if not isinstance(api, dict):
            raise InputError(f"'{api_name}' must be an object.")
        validate_local_url(api_name, api.get("baseUrl"))
        validate_command(f"{api_name}.startCommand", api.get("startCommand"))

    databases = data.get("databases")
    if not isinstance(databases, list) or not databases:
        raise InputError("'databases' must contain at least one local database definition.")
    for index, database in enumerate(databases):
        if not isinstance(database, dict):
            raise InputError(f"'databases[{index}]' must be an object.")
        require_string(database, "id")
        compose_file = Path(require_string(database, "composeFile")).expanduser()
        if not compose_file.is_absolute():
            raise InputError(f"'databases[{index}].composeFile' must be absolute.")
        if check_paths and not compose_file.is_file():
            raise InputError(f"Docker Compose file does not exist: {compose_file}")
        services = database.get("services")
        if not isinstance(services, list) or not services or not all(isinstance(item, str) and item for item in services):
            raise InputError(f"'databases[{index}].services' must contain service names.")
        prefixes = database.get("environmentVariablePrefixes")
        if not isinstance(prefixes, list) or not all(isinstance(item, str) and item for item in prefixes):
            raise InputError(f"'databases[{index}].environmentVariablePrefixes' must be a string array.")
        validate_command(f"databases[{index}].resetCommand", database.get("resetCommand"))

    linqpad = data.get("linqPad")
    if not isinstance(linqpad, dict):
        raise InputError("'linqPad' must be an object.")
    harness_directory = Path(require_string(linqpad, "harnessDirectory")).expanduser()
    if not harness_directory.is_absolute():
        raise InputError("'linqPad.harnessDirectory' must be absolute.")
    if check_paths and not harness_directory.is_dir():
        raise InputError(f"LINQPad harness directory does not exist: {harness_directory}")
    validate_command("linqPad.runnerCommand", linqpad.get("runnerCommand"))

    for item in data.get("inputData", []):
        if not isinstance(item, dict):
            raise InputError("Each 'inputData' entry must be an object.")
        require_string(item, "id")
        require_string(item, "description")
        location = Path(require_string(item, "location")).expanduser()
        if check_paths and not location.exists():
            raise InputError(f"Input data location does not exist: {location}")


def copy_factory_controls(target: Path) -> None:
    files = {
        TARGET_CONTROLS_ROOT / "AGENTS.md": target / "AGENTS.md",
        TARGET_CONTROLS_ROOT / ".github/copilot-instructions.md": target / ".github/copilot-instructions.md",
        PLAYBOOK_ROOT / "scripts/validate_publication.py": target / "scripts/validate_publication.py",
    }
    for source in (FACTORY_ROOT / "docs").glob("*.md"):
        files[source] = target / "docs" / source.name
    for source in (FACTORY_ROOT / "profiles").glob("*.yaml"):
        files[source] = target / "profiles" / source.name
    for source in (FACTORY_ROOT / "templates").glob("*"):
        if source.is_file():
            files[source] = target / "templates" / source.name
    for source in (FACTORY_ROOT / "schemas").glob("*"):
        if source.is_file():
            files[source] = target / "schemas" / source.name
    for source in (FACTORY_ROOT / "scripts").glob("*"):
        if source.suffix in {".py", ".sh"}:
            files[source] = target / "scripts" / source.name

    for source, destination in files.items():
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            shutil.copy2(source, destination)

    for source_directory, destination_directory in (
        (TARGET_CONTROLS_ROOT / ".github/agents", target / ".github/agents"),
        (TARGET_CONTROLS_ROOT / ".github/skills", target / ".github/skills"),
    ):
        if source_directory.is_dir():
            shutil.copytree(source_directory, destination_directory, dirs_exist_ok=True)


def bootstrap(input_path: Path) -> None:
    data = load_json(input_path)
    validate_input(data)
    target = Path(data["targetRepository"]).expanduser()

    if target.exists() and any(target.iterdir()):
        can_adopt = (target / "migration").is_dir() or bool(
            list(target.glob("*.sln")) + list(target.glob("*.slnx"))
        )
        if not can_adopt:
            raise InputError(
                f"Non-empty target is not an initialized migration workspace or .NET solution: {target}"
            )
    target.mkdir(parents=True, exist_ok=True)

    copy_factory_controls(target)
    migration_directory = target / "migration"
    (migration_directory / "slices").mkdir(parents=True, exist_ok=True)
    (migration_directory / "evidence").mkdir(parents=True, exist_ok=True)
    (migration_directory / "harnesses").mkdir(parents=True, exist_ok=True)

    stored_input = migration_directory / "input.json"
    normalized = json.dumps(data, indent=2, sort_keys=True) + "\n"
    if stored_input.exists() and stored_input.read_text(encoding="utf-8") != normalized:
        raise InputError(f"Stored migration input differs; review before replacing: {stored_input}")
    stored_input.write_text(normalized, encoding="utf-8")

    index_path = migration_directory / "slices/index.json"
    if not index_path.exists():
        index_path.write_text('{\n  "slices": []\n}\n', encoding="utf-8")

    print(f"Analysis and planning workspace ready: {target}")
    print("No target implementation projects were generated. Create and approve a slice design first.")


def new_slice(input_path: Path, slice_id: str, method: str, route: str, capability: str) -> None:
    data = load_json(input_path)
    validate_input(data)
    if not re.fullmatch(r"[a-z][a-z0-9-]+", slice_id):
        raise InputError("Slice ID must use lowercase letters, digits, and hyphens.")
    normalized_method = method.upper()
    if not re.fullmatch(r"[A-Z]+", normalized_method):
        raise InputError("HTTP method must contain letters only.")
    if not route.startswith("/") or any(character.isspace() for character in route):
        raise InputError("Route must start with '/' and contain no whitespace.")
    if not capability.strip():
        raise InputError("Capability must be a non-empty string.")

    target = Path(data["targetRepository"]).expanduser()
    if not target.is_dir():
        raise InputError("Bootstrap the target before creating a slice.")

    slice_directory = target / "migration/slices" / slice_id
    if slice_directory.exists():
        raise InputError(f"Slice already exists: {slice_directory}")
    (slice_directory / "evidence").mkdir(parents=True)

    slice_text = (FACTORY_ROOT / "templates/migration-slice.md").read_text(encoding="utf-8")
    slice_text = slice_text.replace("<capability>", capability)
    slice_text = slice_text.replace("- Slice ID: TODO_REQUIRED", f"- Slice ID: {slice_id}")
    (slice_directory / "slice.md").write_text(slice_text, encoding="utf-8")

    for template_name, destination_name in (
        ("legacy-analysis.md", "legacy-analysis.md"),
        ("implementation-plan.md", "implementation-plan.md"),
        ("observability-plan.md", "observability-plan.md"),
    ):
        template_text = (FACTORY_ROOT / "templates" / template_name).read_text(encoding="utf-8")
        template_text = template_text.replace("TODO_REQUIRED", capability, 1)
        template_text = template_text.replace("- Slice ID: TODO_REQUIRED", f"- Slice ID: {slice_id}")
        (slice_directory / destination_name).write_text(template_text, encoding="utf-8")

    endpoint_text = (FACTORY_ROOT / "templates/endpoint-specification.md").read_text(encoding="utf-8")
    endpoint_text = endpoint_text.replace("<METHOD path>", f"{normalized_method} {route}")
    (slice_directory / "endpoint.md").write_text(endpoint_text, encoding="utf-8")

    lld_text = (FACTORY_ROOT / "templates/low-level-design.md").read_text(encoding="utf-8")
    lld_text = lld_text.replace("TODO_REQUIRED Capability", capability, 1)
    lld_text = lld_text.replace("- Slice ID: TODO_REQUIRED", f"- Slice ID: {slice_id}")
    lld_text = lld_text.replace("- Endpoint(s): TODO_REQUIRED", f"- Endpoint(s): {normalized_method} {route}")
    (slice_directory / "lld.md").write_text(lld_text, encoding="utf-8")

    adr_text = (FACTORY_ROOT / "templates/architecture-decision.md").read_text(encoding="utf-8")
    adr_text = adr_text.replace("<number>", f"{slice_id}-001").replace(
        "<decision>", f"Target design decisions for {capability}"
    )
    (slice_directory / "adr.md").write_text(adr_text, encoding="utf-8")

    lesson_text = (FACTORY_ROOT / "templates/lesson-learned.md").read_text(encoding="utf-8")
    lesson_text = lesson_text.replace("TODO_REQUIRED", slice_id, 1)
    (slice_directory / "lessons.md").write_text(lesson_text, encoding="utf-8")

    scenario_template = json.loads(
        (FACTORY_ROOT / "templates/scenario-catalog.json").read_text(encoding="utf-8")
    )
    scenario_template["sliceId"] = slice_id
    scenario_template["endpoint"] = {"method": normalized_method, "route": route}
    (slice_directory / "scenarios.json").write_text(
        json.dumps(scenario_template, indent=2) + "\n", encoding="utf-8"
    )

    for template_name in ("quality-budget.json", "quality-results.json"):
        template_text = (FACTORY_ROOT / "templates" / template_name).read_text(encoding="utf-8")
        (slice_directory / template_name).write_text(template_text, encoding="utf-8")

    design_review = json.loads(
        (FACTORY_ROOT / "templates/design-review.json").read_text(encoding="utf-8")
    )
    design_review["sliceId"] = slice_id
    (slice_directory / "design-review.json").write_text(
        json.dumps(design_review, indent=2) + "\n", encoding="utf-8"
    )

    evidence_manifest = json.loads(
        (FACTORY_ROOT / "templates/evidence-manifest.json").read_text(encoding="utf-8")
    )
    evidence_manifest["sliceId"] = slice_id
    evidence_manifest["writeScenariosPresent"] = normalized_method not in {"GET", "HEAD", "OPTIONS"}
    evidence_manifest["commands"]["quality"] = (
        f"python3 scripts/validate_slice.py migration/slices/{slice_id} --phase complete"
    )
    (slice_directory / "evidence/manifest.json").write_text(
        json.dumps(evidence_manifest, indent=2) + "\n", encoding="utf-8"
    )

    harness_directory = target / "migration/harnesses" / slice_id
    harness_directory.mkdir(parents=True, exist_ok=True)
    harness_assets = TARGET_CONTROLS_ROOT / ".github/skills/php-dotnet-migration/assets"
    shutil.copy2(harness_assets / "ParityHarnessKit.linq", harness_directory / "_ParityHarnessKit.linq")
    harness_template = (
        "EndpointParityHarness.linq"
        if normalized_method in {"GET", "HEAD", "OPTIONS"}
        else "WriteEndpointParityHarness.linq"
    )
    shutil.copy2(harness_assets / harness_template, harness_directory / f"{slice_id}.linq")

    index_path = target / "migration/slices/index.json"
    index = load_json(index_path)
    index.setdefault("slices", []).append(
        {"id": slice_id, "capability": capability, "method": normalized_method, "route": route, "status": "discovery"}
    )
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(f"Created migration slice: {slice_directory}")


def scaffold_target(input_path: Path, slice_id: str) -> None:
    data = load_json(input_path)
    validate_input(data)
    target = Path(data["targetRepository"]).expanduser()
    slice_directory = target / "migration/slices" / slice_id
    if not slice_directory.is_dir():
        raise InputError(f"Migration slice does not exist: {slice_directory}")

    subprocess.run(
        [
            sys.executable,
            str(FACTORY_ROOT / "scripts/validate_slice.py"),
            str(slice_directory),
            "--phase",
            "design",
        ],
        check=True,
    )

    design_review = load_json(slice_directory / "design-review.json")
    architecture = design_review["architecture"]
    if architecture["selectedProfile"] != "aspnet-core-ef-v1":
        raise InputError(
            "Automatic target scaffolding supports only the reviewed aspnet-core-ef-v1 profile. "
            "Use the approved implementation plan for another selected profile."
        )
    if architecture["profileFit"] != "fit":
        raise InputError(
            "Automatic target scaffolding requires profileFit='fit'. An adapted architecture "
            "must be scaffolded from its reviewed component and dependency plan."
        )

    selected_components = architecture["selectedComponents"]
    allowed_components = {
        "Api",
        "Contracts",
        "Application",
        "Domain",
        "Infrastructure.Persistence",
        "Infrastructure.Integrations",
        "Compatibility",
    }
    if not all(isinstance(component, str) for component in selected_components):
        raise InputError("Every selected architecture component must be a string.")
    unknown_components = sorted(set(selected_components) - allowed_components)
    if unknown_components:
        raise InputError(f"Unknown aspnet-core-ef-v1 components: {', '.join(unknown_components)}")
    missing_components = sorted({"Api", "Contracts", "Application"} - set(selected_components))
    if missing_components:
        raise InputError(
            "The ASP.NET Core Web API reference profile requires selected components: "
            + ", ".join(missing_components)
        )

    if list(target.glob("*.sln")) or list(target.glob("*.slnx")):
        print(f"Reviewed design accepted; existing target solution retained: {target}")
        return

    with tempfile.TemporaryDirectory(prefix="migration-target-") as temporary_directory:
        generated = Path(temporary_directory) / "target"
        subprocess.run(
            [
                str(FACTORY_ROOT / "scripts/new-migration-solution.sh"),
                data["solutionName"],
                str(generated),
                data.get("targetFramework", "net10.0"),
                ",".join(selected_components),
            ],
            check=True,
        )
        for solution in list(generated.glob("*.sln")) + list(generated.glob("*.slnx")):
            shutil.copy2(solution, target / solution.name)
        shutil.copytree(generated / "src", target / "src")
        shutil.copytree(generated / "tests", target / "tests")

    copy_factory_controls(target)
    print(f"Target solution scaffolded from approved design: {target}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PHP-to-.NET migration factory orchestration")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="Validate a migration input file")
    validate_parser.add_argument("input", type=Path)
    validate_parser.add_argument("--skip-paths", action="store_true", help="Validate structure without checking paths")

    bootstrap_parser = subparsers.add_parser(
        "bootstrap", help="Create or adopt an analysis and planning workspace without target code"
    )
    bootstrap_parser.add_argument("input", type=Path)

    slice_parser = subparsers.add_parser("new-slice", help="Create an incremental endpoint slice")
    slice_parser.add_argument("input", type=Path)
    slice_parser.add_argument("--id", required=True)
    slice_parser.add_argument("--method", required=True)
    slice_parser.add_argument("--route", required=True)
    slice_parser.add_argument("--capability", required=True)

    scaffold_parser = subparsers.add_parser(
        "scaffold-target", help="Generate target projects after an approved design review"
    )
    scaffold_parser.add_argument("input", type=Path)
    scaffold_parser.add_argument("--slice", required=True)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.command == "validate":
            validate_input(load_json(args.input), check_paths=not args.skip_paths)
            print(f"Migration input is valid: {args.input}")
        elif args.command == "bootstrap":
            bootstrap(args.input)
        elif args.command == "new-slice":
            new_slice(args.input, args.id, args.method, args.route, args.capability)
        elif args.command == "scaffold-target":
            scaffold_target(args.input, args.slice)
        return 0
    except (InputError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())