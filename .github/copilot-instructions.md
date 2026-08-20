# Copilot Instructions

Follow the technology-agnostic method in `/docs/00-technology-agnostic-core.md`, the profile contract in `/factory/README.md`, and the repository-wide rules in `/AGENTS.md`.

Use the source and target profiles selected by the migration slice. For the ASP.NET Core reference profile, use `/factory/profiles/aspnet-migration-v1/target-profile.yaml` as the architecture source of truth and `/factory/profiles/aspnet-migration-v1/dependency-rules.md` as its explanation. Do not apply that architecture to unrelated target stacks. Do not invent projects, dependencies, or compatibility patterns outside the selected profile; report unresolved fit-gap decisions instead.

When the request is specifically a PHP Web API to ASP.NET Core migration, load the
`php-dotnet-migration` skill and use
`/factory/implementation-packs/php-webapi-to-aspnet-core/`. Treat its bundled
`aspnet-core-ef-v1` profile as a selectable Web API specialization, not as a replacement for the
general profile or as a rule for event-driven, batch, or UI workloads.

Before generating target implementation code, require a reviewed test strategy that runs against the legacy baseline and demonstrates that it detects a controlled known-bad result. If it is missing, establish the specification, harness, sanitized fixtures, baseline, and test commands first, or stop and report the unresolved testability risk. Preserve accepted tests as regression assets and add a reproducing test before fixing a discovered defect.

Use Git status and diffs to keep changes small, reviewable, and separated from unrelated cleanup. Report the starting state, changed files, and validation results. Do not create commits, rewrite history, or discard existing changes unless the user explicitly requests it.

For documentation changes, keep examples organization-neutral, link new phases from `README.md`, update the corresponding reusable template, and run `python3 scripts/validate_playbook.py` before completion.
