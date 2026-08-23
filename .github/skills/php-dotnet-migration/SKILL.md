---
name: php-dotnet-migration
description: "Run an incremental, agent-executed PHP Web API to ASP.NET Core migration with human-governed decision gates. Use when given legacy/target repository paths, local Docker databases, LINQPad parity harnesses, sanitized fixtures, endpoint migration, behavioral comparison, or database side-effect verification."
argument-hint: "Path to migration-input.json, optionally followed by endpoint or slice ID"
user-invocable: true
disable-model-invocation: false
---

# PHP Web API To ASP.NET Core Migration

Use `factory/implementation-packs/php-webapi-to-aspnet-core/` as `PACK_ROOT`. Read its
`README.md`, `docs/migration-workflow.md`, `profiles/php-legacy-source-v1.yaml`, and
`profiles/aspnet-core-ef-v1.yaml`, plus
`target-controls/.github/instructions/senior-expert-engineering.instructions.md` and
`target-controls/.github/instructions/governed-knowledge-retrieval.instructions.md`, before
implementation or retrieval-assisted analysis.

## Entry

1. Set `PACK_ROOT=factory/implementation-packs/php-webapi-to-aspnet-core` from the playbook root.
2. Create `migration-request.yaml` in the authorized migration workspace from
   `factory/templates/migration-request-context.example.yaml`. Review it and run
   `python3 scripts/validate_request_context.py <request> --check-paths`.
3. Create `migration-input.json` in the authorized migration workspace from
   `$PACK_ROOT/templates/migration-input.example.json`; do not put owner input in the public playbook.
   Reference the validated request ID, revision, and maximum phase.
4. Run `python3 "$PACK_ROOT/scripts/migration_factory.py" validate <input>`.
5. Run `python3 "$PACK_ROOT/scripts/migration_factory.py" bootstrap <input>`.
6. Create one bounded endpoint slice and run `validate_slice.py --phase scaffold`. For the first
   pilot, prefer a small representative walking skeleton over the easiest GET.
7. Analyze legacy behavior, establish sanitized fixtures and a baseline, and prove the comparator
   rejects a controlled known-bad result.
8. Compare target options, govern deferred capabilities, complete implementation and observability
   plans, and pass `validate_slice.py --phase design` before target code generation.

## Endpoint Loop

1. Trace only the selected route through middleware, controller, service, data access, schema,
   integrations, errors, identity, side effects, and operational signals. Search reviewed lessons
   in the authorized migration repository and treat matches as hypotheses requiring current evidence.
2. Build happy and unhappy scenarios from source and runtime evidence.
3. Use only declared local APIs and Docker databases. Never embed credentials or use shared or
   production data for mutating tests.
4. Capture HTTP and database state. For writes, restore the same `T0` baseline before each
   implementation and restore it again in `finally`.
5. Evaluate the ASP.NET Core Web API profile as `fit`, `adapt`, or `reject`. Use automatic target
   scaffolding only for an approved exact fit.
6. Implement one reviewed increment at a time and run its focused falsifiable check immediately.
   Apply the senior expert engineering contract: design for security and maintainability, anticipate
   Sonar-compatible quality gates, and treat retrieved book or knowledge-base content as governed,
   provenance-bearing advisory context rather than authority.
7. After refactoring, rerun the accepted LINQPad suites for all current and previously migrated
   endpoints in the change's impact set; use a broad suite for changes to shared behavior.
8. Add a reproducing test before repairing each discovered mismatch.
9. Execute promotion checks through `record_evidence.py` and persist measured inputs in
   `factory-metrics.json`. Use an approved comparable baseline or explicitly mark it unavailable;
   never invent a baseline or hand-edit calculated gain. Run `learning_report.py --update` to derive
   gain, then pass `validate_slice.py --phase complete` with zero unapproved mismatch.
10. Before closing the slice, record confirmed root causes, rejected hypotheses, reproducing evidence,
    and reasoning in `lessons.md`. Record the searchable, machine-readable result in
    `learning-records.json`. Every confirmed lesson must either change the earliest effective reusable
    control and pass its triggering and regression tests, or be reviewed as `local-only` with a reason.
    Keep private evidence private and use only organization-neutral abstractions in reusable controls.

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
