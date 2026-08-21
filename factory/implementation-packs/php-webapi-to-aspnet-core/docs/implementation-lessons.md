# Reusable Implementation Lessons

These lessons are generalized controls derived from implementation and review evidence. They are
not a review of, or dependency on, any source application. Apply each lesson only when the current
legacy analysis and selected target profile support it.

## Repository-Backed Learning Loop

The authorized migration repository is the durable memory for evidence-rich lessons. Before starting
a slice, the agent searches reviewed lessons by symptom, dependency, provider/runtime version,
capability, and failure stage. Matching lessons become ranked root-cause hypotheses and suggested
probes; they are not proof that the same cause exists in the current application.

When an issue is resolved, the agent records its observable signature, context and preconditions,
reproducing evidence, confirmed root cause, competing causes eliminated, correction, regression test,
earlier-detection rule, applicability limits, confidence, and search tags in the slice `lessons.md`.
The record is reviewed before future agents treat it as reusable knowledge.

Keep two distinct outputs:

| Location | Content | Purpose |
| --- | --- | --- |
| Authorized migration repository | Detailed evidence, private identifiers, commands, versions, and local root-cause record | Diagnose later slices and related private migrations |
| Public implementation pack | Organization-neutral rule and changed profile, template, validator, generator, harness, or runbook | Improve future migrations without publishing private evidence |

Agent memory or a retrospective paragraph alone is insufficient. A useful lesson either changes a
reusable control or records why it is intentionally local. When a future migration confirms or
contradicts the pattern, update its confidence and applicability rather than duplicating folklore.

## Patterns Worth Reusing

- Keep transport adapters thin: bind, authorize, invoke one application use case, and map outcomes.
- Keep public request, response, and error shapes separate from persistence models.
- Return typed application outcomes instead of transport-specific result types.
- Separate provider-neutral ports from database and external-system adapters.
- Derive persistence ports from use-case read/write requirements; repository naming is acceptable,
  but generated EF entities and generic CRUD operations do not define the interface.
- Use narrow, no-tracking read projections, asynchronous I/O, and cancellation tokens.
- Model separate physical databases or transactional boundaries explicitly.
- Isolate proven legacy timestamp, null, encoding, binding, and serialization behavior in a
  compatibility boundary with an owner and removal criterion.
- Keep unit, contract, architecture, differential, and database-backed integration tests distinct.
- Treat accepted LINQPad suites as cumulative regression controls and rerun all affected historical
  endpoint suites after refactoring shared or endpoint-specific code.
- Document preserved wire quirks and approved deviations instead of silently normalizing them.

## Patterns Requiring Evidence

### Separate Port Assembly

A dedicated repository or abstractions project can clarify ownership when multiple independently
deployed applications share stable contracts. Otherwise, it adds a project and indirection without
proven value. Keep use-case-specific ports near their application owners by default.

### Application Coupled To Public Contracts

Using transport DTOs directly in application services reduces mapping but couples use cases to wire
format and serialization decisions. Prefer transport-neutral application inputs and outcomes. Any
deliberate coupling belongs in the reviewed architecture decision with its expected lifetime.

### Check-Then-Write With Silent No-Op

Reading a row, attempting an update, and silently succeeding when the row disappears creates a race
and hides the real outcome. Prefer an atomic predicate, optimistic concurrency token, or affected-row
result that the use case maps explicitly to not-found or conflict behavior.

### Unconditional Post-Write Re-Read

A re-read may be required when triggers, defaults, computed columns, or generated identifiers affect
the response. Without that evidence it doubles database work and introduces another failure point.
Return known state where safe or use a provider-supported returning operation.

### Large HTTP Outcome Mapping

Explicit transport mapping is valuable, but a controller becomes hard to audit when result mapping
dominates it. Extract a tested endpoint result mapper while keeping status-code ownership in the API
boundary rather than moving HTTP semantics into Application.

### Custom Body Binding

Custom binders are compatibility components, not a default design. Use framework model binding unless
the accepted legacy baseline proves unusual body forms, duplicate-key behavior, or normalization that
must be preserved. Give each custom binder a compatibility ID and direct contract tests.

### Legacy Wire Names As Code Names

Prefer idiomatic target-language names plus explicit serialization metadata. Preserve unusual code
identifiers only when binding, reflection, or another runtime behavior requires exact names and tests
prove that requirement.

### Direct System Time

Inject `TimeProvider` or an application clock port. Direct system-time calls make boundary, timezone,
and failure scenarios difficult to reproduce and often lead to tests of internal formatter methods
instead of observable behavior.

### Exhaustive Rows As Behavioral Coverage

Running probes against every accessible row can expose data-shape problems, but rows are not program
branches. Define scenarios across input variants, identity, data state, boundaries, and dependency
outcomes. Record the sampling rule and residual uncertainty when time or access prevents complete
characterization.

Repeated full-dataset passes are still valuable for discovering data-dependent performance. Treat a
record that remains slow across controlled passes as a candidate for investigation, correlate the
case with database and application diagnostics, and create a reproducible performance test before
optimizing. A single elapsed-time observation can instead reflect warm-up, cache order, container
contention, locks, network variation, logging overhead, or an external dependency.

### Temporary File Transport

SFTP can be a controlled transitional adapter when dependent applications still require legacy file
semantics. Keep it behind a capability-specific application port, test it against a realistic local
service, and give the deferral an owner, safeguards, monitoring, recovery, reconciliation, and a
removal criterion. Do not assume that a future object-storage adapter has filesystem-equivalent
rename, locking, listing, path, timestamp, or consistency behavior.

Use dependency injection in CompositionRoot to select local-directory, SFTP, or Blob implementations;
do not branch on providers inside application use cases. Require every implementation to pass the
same capability-contract suite, with additional provider-specific integration tests where semantics
differ.

## Workflow Corrections

1. Analyze the legacy execution path and operational boundary before selecting target components.
2. Establish sanitized fixtures, an accepted baseline, and controlled known-bad detection before
   target implementation.
3. Compare architecture options and approve fit, adaptation, or rejection of the reference profile.
4. Record intentional staged omissions with ownership, safeguards, monitoring, and acceptance criteria.
5. Define contracts, application behavior, persistence/integration adapters, and diagnostics as
   reviewable increments with a focused validation check for each increment.
6. Convert recurring findings into a profile, template, validator, generator, harness, or explicit
   decision. A retrospective note alone is not a reusable factory improvement.
