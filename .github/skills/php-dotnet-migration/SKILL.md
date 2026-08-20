---
name: php-dotnet-migration
description: "Run an incremental, nearly unattended PHP Web API to ASP.NET Core migration from the playbook implementation pack. Use when given legacy/target repository paths, local Docker databases, LINQPad parity harnesses, sanitized fixtures, endpoint migration, behavioral comparison, or database side-effect verification."
argument-hint: "Path to migration-input.json, optionally followed by endpoint or slice ID"
user-invocable: true
disable-model-invocation: false
---

# PHP Web API To ASP.NET Core Migration

Use `factory/implementation-packs/php-webapi-to-aspnet-core/` as `PACK_ROOT`. Read its
`README.md`, `docs/migration-workflow.md`, `profiles/php-legacy-source-v1.yaml`, and
`profiles/aspnet-core-ef-v1.yaml` before implementation.

## Entry

1. Set `PACK_ROOT=factory/implementation-packs/php-webapi-to-aspnet-core` from the playbook root.
2. Create `migration-input.json` in the authorized migration workspace from
   `$PACK_ROOT/templates/migration-input.example.json`; do not put owner input in the public playbook.
3. Run `python3 "$PACK_ROOT/scripts/migration_factory.py" validate <input>`.
4. Run `python3 "$PACK_ROOT/scripts/migration_factory.py" bootstrap <input>`.
5. Create one bounded endpoint slice and run `validate_slice.py --phase scaffold`.
6. Analyze legacy behavior, establish sanitized fixtures and a baseline, and prove the comparator
   rejects a controlled known-bad result.
7. Compare target options, govern deferred capabilities, complete implementation and observability
   plans, and pass `validate_slice.py --phase design` before target code generation.

## Endpoint Loop

1. Trace only the selected route through middleware, controller, service, data access, schema,
   integrations, errors, identity, side effects, and operational signals.
2. Build happy and unhappy scenarios from source and runtime evidence.
3. Use only declared local APIs and Docker databases. Never embed credentials or use shared or
   production data for mutating tests.
4. Capture HTTP and database state. For writes, restore the same `T0` baseline before each
   implementation and restore it again in `finally`.
5. Evaluate the ASP.NET Core Web API profile as `fit`, `adapt`, or `reject`. Use automatic target
   scaffolding only for an approved exact fit.
6. Implement one reviewed increment at a time and run its focused falsifiable check immediately.
7. Add a reproducing test before repairing each discovered mismatch.
8. Persist referenced evidence and pass `validate_slice.py --phase complete` with zero unapproved
   mismatch before advancing to another slice.

## Ownership Boundary

The solution team owns design, implementation, local executable checks, and evidence needed for an
enterprise handoff. When another team owns CI/CD, infrastructure, hosting, credentials, or
environment access, record its owner, service-management request, expected checks, and acceptance
evidence. Do not create speculative organization-specific deployment assets.

## Blocking Conditions

Stop only for invalid or missing owner input, a secret the user must enter directly, a non-local or
destructive operation, a deliberate contract change needing approval, an unresolved architecture
fit-gap, or a harness unavailable in the current environment. Record the smallest owner action that
unblocks progress.