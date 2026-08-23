---
name: php-dotnet-migration
description: "Run an incremental, agent-executed PHP Web API to ASP.NET Core migration with human-governed decision gates. Use when given legacy/target repository paths, local Docker databases, LINQPad parity harnesses, sanitized fixture input, endpoint migration, behavioral comparison, or database side-effect verification."
argument-hint: "Path to migration-input.json, optionally followed by endpoint or slice ID"
user-invocable: true
disable-model-invocation: false
---

# PHP-to-.NET Incremental Migration

## Entry

1. Locate the reviewed migration request context and validate it with
   `python3 scripts/validate_request_context.py <request> --check-paths` when the neutral validator
   is present in the authorized factory workspace.
2. Locate or create `migration-input.json` from `templates/migration-input.example.json` and
   reference the validated request ID, revision, and maximum phase.
3. Run `python3 scripts/migration_factory.py validate <input>`.
4. Run `python3 scripts/migration_factory.py bootstrap <input>`.
5. Read `docs/unattended-operation.md` and `docs/migration-workflow.md`.

Do not assume the reference target profile is selected. Derive required responsibilities from
legacy evidence, compare alternatives, and obtain design approval before target code generation.

## Endpoint Loop

1. Select the requested endpoint. If none is given, inventory routes. For the first pilot choose a
   small representative walking skeleton that exercises the important risks (auth, validation,
   persistence, failure outcomes, compatibility, observability, and a write when applicable).
   Later slices are sequenced by risk, business value, dependency, and learning value. Search reviewed
   lessons in the authorized migration repository and treat matches as hypotheses requiring evidence.
2. Create a slice with `migration_factory.py new-slice`.
3. Run `validate_slice.py <slice-directory> --phase scaffold` and keep `legacy-analysis.md`,
   `endpoint.md`, `lld.md`, `adr.md`, `implementation-plan.md`, `observability-plan.md`,
   `design-review.json`, and `scenarios.json` current during discovery and planning.
4. Trace route, middleware, controller, service, repository/SQL, schema objects, integrations,
   validation, errors, and side effects. Read only the path needed for this endpoint.
5. Populate `endpoint.md` and `scenarios.json` with happy, unhappy, route-shape, method, auth,
   validation, not-found, conflict, dependency-failure, and data-edge cases supported by evidence.
6. Start declared local Docker database services. Confirm their health and schema/fixture state.
7. Start the legacy API. Complete the generated LINQPad harness under `migration/harnesses/`.
8. Capture HTTP and database behavior. For writes, use the same `T0` baseline for legacy and .NET,
   compare resulting states, and restore `T0` in `finally`.
9. Run the comparator known-bad self-test. Persist the accepted legacy baseline as JSON.
10. Compare architecture options, record fit/adapt/reject, govern every deferred capability, and
   define structured diagnostic events, alerts, redaction, and time-bounded verbosity.
11. Complete the implementation plan and pass `validate_slice.py <slice-directory> --phase design`.
12. Scaffold the selected target architecture. Use `migration_factory.py scaffold-target` only
   for an approved exact fit with the ASP.NET Core reference profile.
13. Implement the planned target increments and run focused checks after each increment.
14. Run unit, architecture, contract, integration, LINQPad differential, diagnostic-event, and
   database-state checks.
15. After refactoring, rerun the accepted LINQPad suites for every current and previously migrated
    endpoint in the change's impact set; run all migrated endpoints when shared behavior can be affected.
16. Classify differences as match, approved delta with decision ID, or mismatch. Never classify a
    mismatch as framework noise without a case-specific approved decision.
17. Add a reproducing test, repair each mismatch, and repeat until no unapproved mismatch remains.
18. Run promotion checks through `record_evidence.py`, persist all reports and measured factory
    metrics referenced by the evidence manifest, and run `learning_report.py --update` to derive
    gain from an approved comparable baseline. Mark an unavailable baseline honestly; never estimate
    or hand-edit calculated gain. Then run
    `validate_slice.py <slice-directory> --phase complete`.
19. Update slice status. Move to the next endpoint only after completion validation passes.
20. Complete `lessons.md` with confirmed root causes, rejected hypotheses, and reasoning. Record the
    searchable result in `learning-records.json`. Each confirmed lesson changes and revalidates the
    earliest effective reusable control or records a reviewed `local-only` decision. Keep source
    evidence private, generalize reusable lessons without organization identifiers, and run
    `validate_publication.py` with the private denylist before publishing factory changes.

## Implementation Controls

- Controller: bind, authorize, map, invoke one use case, translate the result.
- Application: transport-neutral input/result models and ports; no Contracts, ASP.NET Core, or EF.
- Persistence: use-case-specific query/store ports, explicit projections, and write outcomes; no
  generic repository requirement and no silent no-op writes.
- Mapping: pure `ToDto`/`ToCommand` extensions at the boundary that knows both types.
- Time: injected `TimeProvider` or application clock port.
- Writes: atomic predicates or affected-row/concurrency outcomes; no check-then-success race.
- Responses: no null-forgiving post-write reads.
- Re-reads: only with evidence that database-generated state is required.
- Legacy binding/casing: Compatibility plus tests, never a default convention.

Run `python3 scripts/validate_architecture.py <target-root> --strict-warnings` and the slice
completion validator before completion.

## Blocking Conditions

Stop only for an invalid/missing owner input, a secret prompt the user must type directly, a
non-local or destructive operation, an intentional contract change requiring approval, or a
harness that cannot be executed in the available environment. Record the exact blocker and the
smallest owner action required.
