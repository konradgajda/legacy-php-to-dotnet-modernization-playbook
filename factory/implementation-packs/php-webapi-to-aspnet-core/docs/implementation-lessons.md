# Reusable Implementation Lessons

These lessons are generalized controls derived from implementation and review evidence. They are
not a review of, or dependency on, any source application. Apply each lesson only when the current
legacy analysis and selected target profile support it.

## Patterns Worth Reusing

- Keep transport adapters thin: bind, authorize, invoke one application use case, and map outcomes.
- Keep public request, response, and error shapes separate from persistence models.
- Return typed application outcomes instead of transport-specific result types.
- Separate provider-neutral ports from database and external-system adapters.
- Use narrow, no-tracking read projections, asynchronous I/O, and cancellation tokens.
- Model separate physical databases or transactional boundaries explicitly.
- Isolate proven legacy timestamp, null, encoding, binding, and serialization behavior in a
  compatibility boundary with an owner and removal criterion.
- Keep unit, contract, architecture, differential, and database-backed integration tests distinct.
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
