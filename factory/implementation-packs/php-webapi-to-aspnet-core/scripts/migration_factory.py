#!/usr/bin/env python3
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml


FACTORY_ROOT = Path(__file__).resolve().parent.parent
PLAYBOOK_ROOT = FACTORY_ROOT.parents[2]
TARGET_CONTROLS_ROOT = FACTORY_ROOT / "target-controls"
PACK_MANIFEST_PATH = FACTORY_ROOT / "pack.json"
TARGET_PACK_RECORD = Path(".migration-factory/pack.json")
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

    if data.get("schemaVersion") != 2:
        raise InputError("'schemaVersion' must be 2.")

    migration_id = require_string(data, "migrationId")
    if not re.fullmatch(r"[a-z][a-z0-9-]+", migration_id):
        raise InputError("'migrationId' must use lowercase letters, digits, and hyphens.")

    solution_name = require_string(data, "solutionName")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9.]+", solution_name):
        raise InputError("'solutionName' must start with a letter and contain letters, digits, or periods.")

    request_context = data.get("requestContext")
    if not isinstance(request_context, dict):
        raise InputError("'requestContext' must be an object.")
    request_context_path = Path(require_string(request_context, "path")).expanduser()
    request_id = require_string(request_context, "requestId")
    require_string(request_context, "revision")
    maximum_phase = require_string(request_context, "maximumPhase")
    if maximum_phase not in {"discovery", "test-design", "design", "implementation", "review-ready"}:
        raise InputError("'requestContext.maximumPhase' is invalid.")
    if not request_context_path.is_absolute():
        raise InputError("'requestContext.path' must be absolute.")
    if not re.fullmatch(r"[a-z][a-z0-9-]+", request_id):
        raise InputError("'requestContext.requestId' must use lowercase letters, digits, and hyphens.")
    if check_paths:
        try:
            request_document = yaml.safe_load(request_context_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, yaml.YAMLError) as error:
            raise InputError(f"Cannot load request context {request_context_path}: {error}") from error
        if not isinstance(request_document, dict) or request_document.get("schemaVersion") != 1:
            raise InputError("Referenced request context must use schemaVersion 1.")
        referenced_id = request_document.get("request", {}).get("id")
        if referenced_id != request_id:
            raise InputError(
                f"Referenced request context ID '{referenced_id}' does not match '{request_id}'."
            )
        referenced_phase = request_document.get("execution", {}).get("maximumPhase")
        if referenced_phase != maximum_phase:
            raise InputError(
                f"Referenced request context maximum phase '{referenced_phase}' does not match '{maximum_phase}'."
            )

    legacy_repository = Path(require_string(data, "legacyRepository")).expanduser()
    target_repository = Path(require_string(data, "targetRepository")).expanduser()
    if not legacy_repository.is_absolute() or not target_repository.is_absolute():
        raise InputError("Repository paths must be absolute for agent-executed operation.")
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


def load_pack_manifest() -> dict[str, Any]:
    manifest = load_json(PACK_MANIFEST_PATH)
    for field in ("id", "version", "kernelCompatibility"):
        require_string(manifest, field)
    return manifest


def load_target_profile(profile_id: str) -> dict[str, Any]:
    path = FACTORY_ROOT / "profiles" / f"{profile_id}.yaml"
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise InputError(f"Cannot load selected target profile {profile_id}: {error}") from error
    if not isinstance(value, dict):
        raise InputError(f"Selected target profile must be a mapping: {profile_id}")
    return value


def managed_factory_files(target: Path) -> dict[Path, Path]:
    files = {
        TARGET_CONTROLS_ROOT / "AGENTS.md": target / "AGENTS.md",
        TARGET_CONTROLS_ROOT / ".github/copilot-instructions.md": target / ".github/copilot-instructions.md",
        PLAYBOOK_ROOT / "scripts/validate_publication.py": target / "scripts/validate_publication.py",
        PLAYBOOK_ROOT / "scripts/validate_request_context.py": target / "scripts/validate_request_context.py",
        PLAYBOOK_ROOT / "factory/schemas/migration-request-context.schema.json": target / "schemas/migration-request-context.schema.json",
        PLAYBOOK_ROOT / "factory/templates/migration-request-context.example.yaml": target / "templates/migration-request-context.example.yaml",
        PLAYBOOK_ROOT / "factory/templates/migration-request-context.md": target / "templates/migration-request-context.md",
        FACTORY_ROOT / "requirements.txt": target / "requirements-migration-factory.txt",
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

    for source_directory, destination_directory in (
        (TARGET_CONTROLS_ROOT / ".github/agents", target / ".github/agents"),
        (TARGET_CONTROLS_ROOT / ".github/instructions", target / ".github/instructions"),
        (TARGET_CONTROLS_ROOT / ".github/skills", target / ".github/skills"),
    ):
        if source_directory.is_dir():
            for source in source_directory.rglob("*"):
                if source.is_file():
                    files[source] = destination_directory / source.relative_to(source_directory)
    return files


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_pack_record(target: Path, files: dict[Path, Path]) -> None:
    record = load_pack_manifest()
    record["managedFiles"] = {
        destination.relative_to(target).as_posix(): sha256_file(source)
        for source, destination in sorted(files.items(), key=lambda item: item[1].as_posix())
    }
    destination = target / TARGET_PACK_RECORD
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def copy_factory_controls(target: Path) -> None:
    files = managed_factory_files(target)
    source_manifest = load_pack_manifest()
    record_path = target / TARGET_PACK_RECORD
    if record_path.is_file():
        target_manifest = load_json(record_path)
        if target_manifest.get("version") != source_manifest["version"]:
            raise InputError(
                "Target controls use implementation pack version "
                f"{target_manifest.get('version', '<unknown>')}; current version is "
                f"{source_manifest['version']}. Run 'migration_factory.py upgrade <input>' "
                "and review the proposed changes before applying them."
            )
        drifted = [
            destination.relative_to(target).as_posix()
            for source, destination in files.items()
            if destination.is_file() and destination.read_bytes() != source.read_bytes()
        ]
        if drifted:
            raise InputError(
                "Managed factory controls differ from the recorded pack version: "
                + ", ".join(sorted(drifted))
                + ". Run the explicit upgrade command to review and reconcile them."
            )
    else:
        conflicts = [
            destination.relative_to(target).as_posix()
            for source, destination in files.items()
            if destination.is_file() and destination.read_bytes() != source.read_bytes()
        ]
        if conflicts:
            raise InputError(
                "Target contains unversioned factory-control files that differ from this pack: "
                + ", ".join(sorted(conflicts))
                + ". Run the explicit upgrade command to review adoption."
            )

    for source, destination in files.items():
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            shutil.copy2(source, destination)
    write_pack_record(target, files)


def upgrade_controls(input_path: Path, apply_changes: bool) -> None:
    data = load_json(input_path)
    validate_input(data)
    target = Path(data["targetRepository"]).expanduser()
    if not target.is_dir():
        raise InputError(f"Target repository does not exist: {target}")

    files = managed_factory_files(target)
    changes: list[tuple[Path, Path]] = []
    for source, destination in files.items():
        if not destination.is_file() or destination.read_bytes() != source.read_bytes():
            changes.append((source, destination))

    if not changes:
        write_pack_record(target, files)
        print(f"Factory controls already match pack {load_pack_manifest()['version']}.")
        return

    if not apply_changes:
        for source, destination in sorted(changes, key=lambda item: item[1].as_posix()):
            before = destination.read_text(encoding="utf-8").splitlines(keepends=True) if destination.is_file() else []
            after = source.read_text(encoding="utf-8").splitlines(keepends=True)
            relative = destination.relative_to(target).as_posix()
            sys.stdout.writelines(
                difflib.unified_diff(before, after, fromfile=f"a/{relative}", tofile=f"b/{relative}")
            )
        print("Review the diff, then rerun with --apply to replace only managed factory controls.")
        return

    for source, destination in changes:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    write_pack_record(target, files)
    print(f"Applied implementation pack {load_pack_manifest()['version']} controls: {target}")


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
    slice_text = slice_text.replace(
        "- Request context ID/revision: TODO_REQUIRED",
        f"- Request context ID/revision: {data['requestContext']['requestId']} / {data['requestContext']['revision']}",
    )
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
    lld_text = lld_text.replace(
        "- Request context ID/revision: TODO_REQUIRED",
        f"- Request context ID/revision: {data['requestContext']['requestId']} / {data['requestContext']['revision']}",
    )
    (slice_directory / "lld.md").write_text(lld_text, encoding="utf-8")

    adr_text = (FACTORY_ROOT / "templates/architecture-decision.md").read_text(encoding="utf-8")
    adr_text = adr_text.replace("<number>", f"{slice_id}-001").replace(
        "<decision>", f"Target design decisions for {capability}"
    )
    (slice_directory / "adr.md").write_text(adr_text, encoding="utf-8")

    lesson_text = (FACTORY_ROOT / "templates/lesson-learned.md").read_text(encoding="utf-8")
    lesson_text = lesson_text.replace("TODO_REQUIRED", slice_id, 1)
    (slice_directory / "lessons.md").write_text(lesson_text, encoding="utf-8")

    learning_records = json.loads(
        (FACTORY_ROOT / "templates/learning-records.json").read_text(encoding="utf-8")
    )
    learning_records["sliceId"] = slice_id
    (slice_directory / "learning-records.json").write_text(
        json.dumps(learning_records, indent=2) + "\n", encoding="utf-8"
    )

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

    metrics = json.loads((FACTORY_ROOT / "templates/factory-metrics.json").read_text(encoding="utf-8"))
    metrics["sliceId"] = slice_id
    metrics["requestContext"]["id"] = data["requestContext"]["requestId"]
    metrics["requestContext"]["revision"] = data["requestContext"]["revision"]
    (slice_directory / "factory-metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )

    design_review = json.loads(
        (FACTORY_ROOT / "templates/design-review.json").read_text(encoding="utf-8")
    )
    design_review["sliceId"] = slice_id
    design_review["requestContext"]["id"] = data["requestContext"]["requestId"]
    design_review["requestContext"]["revision"] = data["requestContext"]["revision"]
    design_review["requestContext"]["maximumPhase"] = data["requestContext"]["maximumPhase"]
    (slice_directory / "design-review.json").write_text(
        json.dumps(design_review, indent=2) + "\n", encoding="utf-8"
    )

    evidence_manifest = json.loads(
        (FACTORY_ROOT / "templates/evidence-manifest.json").read_text(encoding="utf-8")
    )
    evidence_manifest["sliceId"] = slice_id
    evidence_manifest["requestContext"] = {
        "id": data["requestContext"]["requestId"],
        "revision": data["requestContext"]["revision"],
        "maximumPhase": data["requestContext"]["maximumPhase"],
    }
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
    selected_profile = architecture["selectedProfile"]
    if selected_profile != "aspnet-core-ef-v1":
        raise InputError(
            "Automatic target scaffolding supports only the reviewed aspnet-core-ef-v1 profile. "
            "Use the approved implementation plan for another selected profile."
        )
    profile = load_target_profile(selected_profile)
    profile_metadata = profile.get("profile", {})
    selected_version = architecture.get("selectedProfileVersion")
    if selected_version != profile_metadata.get("version"):
        raise InputError(
            f"Design selects {selected_profile} version {selected_version}; this pack provides "
            f"version {profile_metadata.get('version')}. Run an explicit pack upgrade or retain "
            "the reviewed profile assets for the in-flight slice."
        )
    if architecture["profileFit"] != "fit":
        raise InputError(
            "Automatic target scaffolding requires profileFit='fit'. An adapted architecture "
            "must be scaffolded from its reviewed component and dependency plan."
        )

    selected_components = architecture["selectedComponents"]
    projects = profile.get("projects")
    if not isinstance(projects, dict):
        raise InputError("Selected target profile has no project definitions.")
    allowed_components = set(projects)
    if not all(isinstance(component, str) for component in selected_components):
        raise InputError("Every selected architecture component must be a string.")
    unknown_components = sorted(set(selected_components) - allowed_components)
    if unknown_components:
        raise InputError(f"Unknown aspnet-core-ef-v1 components: {', '.join(unknown_components)}")
    required_components = profile.get("scaffolding", {}).get("required_components")
    if not isinstance(required_components, list) or not all(
        isinstance(component, str) for component in required_components
    ):
        raise InputError("Selected target profile has no valid scaffolding.required_components.")
    missing_components = sorted(set(required_components) - set(selected_components))
    if missing_components:
        raise InputError(
            "The ASP.NET Core Web API reference profile requires selected components: "
            + ", ".join(missing_components)
        )

    if list(target.glob("*.sln")) or list(target.glob("*.slnx")):
        print(f"Reviewed design accepted; existing target solution retained: {target}")
        return

    target_framework = profile.get("runtime", {}).get("target_framework")
    if not isinstance(target_framework, str) or not target_framework:
        raise InputError("Selected target profile has no runtime.target_framework.")
    if data.get("targetFramework", target_framework) != target_framework:
        raise InputError(
            f"Exact profile fit requires targetFramework={target_framework}; input requested "
            f"{data.get('targetFramework')}. Record an adapted design instead of automatic scaffolding."
        )

    with tempfile.TemporaryDirectory(prefix="migration-target-") as temporary_directory:
        generated = Path(temporary_directory) / "target"
        subprocess.run(
            [
                str(FACTORY_ROOT / "scripts/new-migration-solution.sh"),
                data["solutionName"],
                str(generated),
                target_framework,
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

    upgrade_parser = subparsers.add_parser(
        "upgrade", help="Preview or explicitly apply a versioned factory-control upgrade"
    )
    upgrade_parser.add_argument("input", type=Path)
    upgrade_parser.add_argument(
        "--apply", action="store_true", help="Apply the reviewed managed-control changes"
    )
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
        elif args.command == "upgrade":
            upgrade_controls(args.input, args.apply)
        return 0
    except (InputError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
