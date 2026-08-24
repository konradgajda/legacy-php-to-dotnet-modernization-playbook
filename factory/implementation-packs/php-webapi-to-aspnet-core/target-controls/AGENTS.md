# Migration Factory Agent Guidance

Use `profiles/php-legacy-source-v1.yaml`, `docs/architecture.md`, and
`docs/migration-workflow.md` to analyze the source and choose a target architecture. Treat
`profiles/aspnet-core-ef-v1.yaml` as a reference candidate, not an automatic architecture.
Apply `.github/instructions/senior-expert-engineering.instructions.md` whenever implementing,
reviewing, refactoring, testing, or migrating production code.

Before generating target implementation code, require a reviewed migration slice with:

- A completed legacy execution-path, dependency, identity, security, and operational analysis.
- An observed legacy baseline and explicit contract.
- Sanitized deterministic fixtures.
- Commands for running the legacy and target checks.
- A controlled known-bad result that the harness demonstrably rejects.
- Versioned Swagger/OpenAPI/controller-derived contract sources whose differences from runtime
  behavior are classified.
- A hashed database-first discovery snapshot kept outside target projects, with provider, version,
  selected objects, and exact scaffold command recorded.
- Recorded parity decisions for every known legacy quirk.
- Compared architecture options and an accepted fit/adapt/reject decision.
- A reviewed LLD, implementation plan, observability plan, and every staged capability decision.

If that evidence is unavailable, build the documentation, specification, and harness first or
record a fit-gap. Do not scaffold projects or claim parity from source reading alone. Run the
slice `design` validation before generating target code.

When the reviewed design selects the ASP.NET Core reference profile, follow these boundaries:

- Controllers bind and authorize, invoke one application use case, and map its result to HTTP.
- Controllers never use `DbContext`, persistence entities, or repository implementations.
- `Application` owns use cases and persistence/integration ports. It has no ASP.NET Core or EF
  Core dependency.
- `Domain` owns business invariants and has no transport, persistence, or compatibility concern.
- `Contracts` owns public request, response, and error DTOs plus serialization metadata.
- `Infrastructure.Persistence` owns EF entities, mappings, queries, repositories, transactions,
  migrations, and `SaveChanges`.
- `Infrastructure.Integrations` owns external HTTP, queue, mail, file, and storage adapters.
- `Compatibility` owns temporary, identified legacy behavior with an owner, test, and removal
  criterion.
- `CompositionRoot` owns startup and DI wiring. `Api` must not reference persistence or integration
  projects, making infrastructure access from controllers structurally impossible.

Use asynchronous I/O and propagate `CancellationToken`. Use parameterized queries. Keep EF
entities inside persistence. Prefer explicit query and command models over generic repositories.

Mapping extension methods use PascalCase. Prefer `source.ToDto()` and `request.ToCommand()`.
Do not write `dto.FromDto()`; when `FromDto` is required by team terminology, use a target
factory such as `Customer.FromDto(dto)`.

Add a reproducing test before fixing a discovered mismatch. Keep changes slice-sized and do
not mix generated EF output, behavioral changes, and unrelated cleanup.
Never copy the discovery ORM snapshot into the target. After design approval, regenerate the
reviewed object set into `Infrastructure.Persistence/Generated` and keep it behind purpose-specific
Application ports.

Use the validated migration request context, its linked `migration-input.json`, and the
`php-dotnet-migration` skill for agent-executed work after the human-governed design and safety
gates pass. Do not exceed the request's phase, task, path, command, model, cost, retry, or time
limits. Run local
Docker databases and both APIs only from declared commands. LINQPad harnesses are executable
specifications and permanent regression assets: cover happy and unhappy behavior, run a known-bad
comparator self-test, persist JSON evidence, compare source/result database state, and restore
write fixtures in `finally`. Run relevant harness cases throughout implementation, not only at the
end.

When all declared endpoint slices for a controller or capability are complete, run the Factory
`capability-review` gate. Apply composition, polymorphism, inheritance, or shared abstractions only
when the reviewed behavior and dependency graph justify them; prefer composition over speculative
inheritance. Rerun every affected accepted endpoint suite after each consolidation step.

Create and update the endpoint specification, LLD, ADRs, evidence manifest, factory metrics,
quality budget, `lessons.md`, and `learning-records.json` as the slice evolves. Produce promotion
evidence with `record_evidence.py`; do not type final success values without command receipts.
Record actual elapsed time, human effort, rework, early defects, and escaped defects. Compare them
only with an approved baseline covering comparable scope. When no defensible baseline exists, mark
it unavailable and do not claim gain. Derive gain with `learning_report.py --update`; never hand-edit
calculated gain fields.

A confirmed lesson is complete only when it changes the earliest effective reusable extractor,
schema, template, profile, golden solution, generator, test, validator, gate, or runbook and both the
triggering case and regression suite pass. If the finding is genuinely project-local, record a
reviewed `local-only` decision and applicability boundary. Search reviewed lessons as hypotheses at
the start of later slices; do not treat retrieval as proof that the old root cause applies.

An intentionally omitted capability is allowed only as an approved deferred-capability record
with a reason, owner, target stage, review date, safeguards, monitoring, and acceptance criteria.
This includes authentication or additional identity support deferred from a one-to-one first
stage. Do not report an approved deferral as accidental parity completion or silently implement it.

Define structured diagnostic events before implementation. Normal production logging and
incident verbosity must be configurable by category; diagnostic verbosity is narrow, audited,
time-bound, automatically restored, and subject to the same redaction rules. Never log secrets,
tokens, full bodies, or personal data for convenience.

The following patterns are forbidden in new target code:

- Check-then-write followed by a repository method that silently succeeds when data disappears.
- Null-forgiving dereferences after writes or reads that can legitimately return no row.
- Unconditional post-write re-reads without evidence of triggers, defaults, or generated values.
- Application references to public Contracts DTOs.
- Controller result switches large enough to dominate the controller; extract a tested API mapper.
- Custom body binders without a compatibility ID and contract tests.
- Direct `DateTime.Now`, `DateTime.UtcNow`, `DateTimeOffset.Now`, or `DateTimeOffset.UtcNow`.
- Legacy wire casing as C# naming when serialization metadata can preserve the contract.

Treat warnings as errors in Release. Require meaningful coverage, zero unapproved parity mismatch,
passing Sonar new-code quality/security gates, reviewed hotspots, dependency/secret scanning, and
measured performance/allocation budgets. Never weaken a gate or exclusion to pass it. Run
`python3 scripts/validate_architecture.py . --strict-warnings` before completing a slice.

When enterprise pipelines, infrastructure, hosting, or environment access are owned by another
team, record the owner, service-management request, requested checks, and acceptance evidence.
Keep locally executable checks runnable and do not invent organization-specific deployment assets.

This factory is organization-neutral and may be published publicly. Never copy customer or employer
names, internal identifiers, domains, workstation paths, proprietary snippets, production-derived
data, logs, screenshots, or completed migration artifacts into it. Generalize lessons into newly
written controls and synthetic examples, record their publication disposition, and run
`python3 scripts/validate_publication.py .` with the private local/CI denylist before publication.
