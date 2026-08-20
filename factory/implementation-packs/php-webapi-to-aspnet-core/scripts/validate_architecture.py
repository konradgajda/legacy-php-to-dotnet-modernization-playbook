#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


ALLOWED_REFERENCES = {
    "Api": {
        "Application",
        "Contracts",
        "Compatibility",
        "Infrastructure.Persistence",
        "Infrastructure.Integrations",
    },
    "Contracts": set(),
    "Application": {"Domain"},
    "Domain": set(),
    "Infrastructure.Persistence": {"Application", "Domain"},
    "Infrastructure.Integrations": {"Application", "Domain"},
    "Compatibility": {"Application", "Contracts"},
}

FORBIDDEN_PACKAGES = {
    "Application": ("Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore"),
    "Domain": ("Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore"),
    "Contracts": ("Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore"),
}


def project_role(project: Path) -> str | None:
    name = project.stem
    for role in sorted(ALLOWED_REFERENCES, key=len, reverse=True):
        if name == role or name.endswith(f".{role}"):
            return role
    return None


def reference_role(include: str) -> str | None:
    return project_role(Path(include.replace("\\", "/")))


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def scan_projects(root: Path, errors: list[str]) -> None:
    for project in sorted((root / "src").glob("**/*.csproj")):
        role = project_role(project)
        if role is None:
            errors.append(f"ARCH006 {project.relative_to(root)}: unknown source project role")
            continue

        tree = ET.parse(project)
        references = [element.get("Include", "") for element in tree.findall(".//ProjectReference")]
        for include in references:
            referenced_role = reference_role(include)
            if referenced_role is None or referenced_role not in ALLOWED_REFERENCES[role]:
                errors.append(
                    f"ARCH006 {project.relative_to(root)}: {role} may not reference {include}"
                )

        packages = [element.get("Include", "") for element in tree.findall(".//PackageReference")]
        for package in packages:
            if any(package.startswith(prefix) for prefix in FORBIDDEN_PACKAGES.get(role, ())):
                errors.append(
                    f"ARCH003 {project.relative_to(root)}: {role} may not reference package {package}"
                )


def report_matches(
    root: Path,
    path: Path,
    text: str,
    pattern: re.Pattern[str],
    rule: str,
    message: str,
    destination: list[str],
) -> None:
    for match in pattern.finditer(text):
        destination.append(
            f"{rule} {path.relative_to(root)}:{line_number(text, match.start())}: {message}"
        )


def scan_sources(root: Path, errors: list[str], warnings: list[str]) -> None:
    source_files = sorted((root / "src").glob("**/*.cs"))
    for path in source_files:
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")

        if "/Controllers/" in f"/{relative}":
            report_matches(
                root,
                path,
                text,
                re.compile(r"\bDbContext\b|\bI[A-Za-z0-9]*Repository\b|Infrastructure\.Persistence"),
                "ARCH001",
                "controller accesses persistence instead of one application use case",
                errors,
            )
            if text.count("=>") > 12:
                warnings.append(
                    f"DESIGN004 {relative}: controller has more than 12 switch arms; consider a tested HTTP result mapper"
                )

        if ".Application/" in relative or ".Domain/" in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"Microsoft\.AspNetCore|Microsoft\.EntityFrameworkCore|\bIActionResult\b"),
                "ARCH003",
                "Application and Domain must remain independent of ASP.NET Core and EF Core",
                errors,
            )

        if ".Application/" in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"using\s+[A-Za-z0-9_.]+\.Contracts(?:\.|;)|\bJsonPropertyName\b"),
                "DESIGN001",
                "Application must use transport-neutral input and result models",
                errors,
            )

        if ".Contracts/" in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"public\s+[A-Za-z0-9_?<>.,\[\]]+\s+[A-Z][A-Z0-9_]{2,}\s*\{"),
                "DESIGN007",
                "prefer idiomatic C# property names with JsonPropertyName for legacy wire casing",
                warnings,
            )

        if "Infrastructure.Persistence" not in relative:
            report_matches(
                root,
                path,
                text,
                re.compile(r"\bSaveChanges(?:Async)?\s*\("),
                "ARCH004",
                "SaveChanges belongs to Infrastructure.Persistence",
                errors,
            )

        report_matches(
            root,
            path,
            text,
            re.compile(r"\bDateTime(?:Offset)?\.(?:UtcNow|Now|Today)\b"),
            "DESIGN006",
            "inject TimeProvider or an application clock port instead of reading system time directly",
            errors,
        )

        report_matches(
            root,
            path,
            text,
            re.compile(r"\b(?:updated|entity|record|payload|response|result)!\."),
            "DESIGN002",
            "null-forgiving post-operation dereference hides a race or missing outcome",
            warnings,
        )

        if "/Binding/" in f"/{relative}" and "HttpRequest" in text:
            warnings.append(
                f"DESIGN005 {relative}: custom request binding requires a documented compatibility ID and contract tests"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate migration target architecture")
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument("--strict-warnings", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    if not (root / "src").is_dir():
        print(f"ERROR: source directory not found: {root / 'src'}", file=sys.stderr)
        return 2

    errors: list[str] = []
    warnings: list[str] = []
    scan_projects(root, errors)
    scan_sources(root, errors, warnings)

    for warning in warnings:
        print(f"WARNING {warning}")
    for error in errors:
        print(f"ERROR {error}")

    if errors or (warnings and args.strict_warnings):
        print(f"Architecture validation failed: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1

    print(f"Architecture validation passed: {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())