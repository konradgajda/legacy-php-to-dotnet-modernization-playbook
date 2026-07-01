# legacy-php-to-dotnet-modernization-playbook

A private, sanitized research and documentation repository for planning and executing a legacy PHP WebAPI to ASP.NET Core WebAPI migration with minimal regression risk.

## What this repository is

This repository is a modernization playbook, analysis workspace, and risk-control knowledge base for a legacy API migration. It is designed to help a team:

- document the legacy estate before implementation starts
- identify semantic and operational risks early
- define compatibility-first migration rules
- compare legacy PHP behavior against new ASP.NET Core behavior
- capture decisions, assumptions, and rollback plans
- prepare sanitized lessons learned for future public writing

## What this repository is not

This repository is **not** a place for:

- client source code
- internal repository names
- real endpoint names, routes, databases, or table names
- credentials, tokens, secrets, or infrastructure identifiers
- screenshots from production or internal systems
- proprietary business logic copied from client systems

Use neutral placeholders such as `LegacySystem`, `LegacyApi`, `TargetApi`, `ExampleEndpoint`, `ExampleDatabase`, and `ExampleConsumer`.

## Why migration risk is mostly behavioral, not syntactic

Rewriting PHP into C# is rarely the hardest part. The larger risk is changing behavior that consumers already depend on, including:

- null versus empty string handling
- loose typing and truthiness rules
- implicit date, timezone, and numeric conversions
- serialized JSON field naming and ordering expectations
- undocumented side effects and hidden business rules
- authentication quirks and inconsistent status code behavior

A migration fails when the new API is internally elegant but externally different in ways that break consumers.

## Why the strategy is compatibility-first

The first migration phase should optimize for preserved external behavior, not internal architectural perfection. That means:

1. document what the legacy endpoint actually does
2. replicate that behavior intentionally in ASP.NET Core
3. isolate improvements that can be deferred safely
4. introduce refactoring only after behavior is understood and protected

Compatibility-first reduces rollout risk, shortens debugging cycles, and makes cutover decisions evidence-based.

## Why old-vs-new API comparison is central

The most reliable migration feedback loop is direct comparison of the legacy response and the candidate replacement response.

A comparison harness should:

- call the old PHP endpoint and the new .NET endpoint with equivalent requests
- normalize expected dynamic values such as timestamps, IDs, or correlation fields
- compare status codes, headers, and response bodies
- classify differences as accepted differences or defects
- create an auditable record of compatibility confidence before cutover

This approach turns migration quality from opinion into measurable evidence.

## Why AI is used as an amplifier, not the source of truth

AI can accelerate:

- PHP code summarization
- endpoint behavior extraction
- dependency mapping
- risk identification
- diagram drafting
- test idea generation
- review checklists

AI must remain conservative. It should separate facts from assumptions, list unknowns, and never invent behavior that has not been observed or documented. Final decisions must come from engineers, runtime evidence, and explicit validation.

## How to use the repository during a real migration

1. Start in `00-governance/` and confirm confidentiality, goals, non-goals, and decision rules.
2. Use `01-research/` to collect modernization references and migration patterns.
3. Use `02-discovery/` templates to inventory endpoints, dependencies, consumers, and unknowns.
4. Track semantic and delivery risks in `03-risk-management/`.
5. Choose a pragmatic target design from `04-target-architecture/`.
6. Define comparison-led validation in `05-testing-strategy/`.
7. Execute endpoint-by-endpoint migration using `06-migration-workflow/`.
8. Use `07-ai-assisted-workflow/` prompts to speed analysis while preserving human review.
9. Keep diagrams current in `08-diagrams/`.
10. Capture sanitized insights for later writing in `09-linkedin-article/`.
11. Reuse the files in `templates/` when documenting each migrated endpoint, ADR, risk, test case, and comparison result.

## Suggested working practice

- inventory before implementation
- prefer low-risk read endpoints first
- treat behavior differences as explicit decisions, not accidental drift
- keep all notes sanitized from the beginning
- require comparison evidence before marking endpoints migrated

## Repository structure

```text
00-governance/              confidentiality, goals, ADR-style decisions
01-research/                modernization notes, case studies, references
02-discovery/               inventory templates and access checklists
03-risk-management/         migration-specific risk tracking and rollback planning
04-target-architecture/     pragmatic ASP.NET Core target guidance
05-testing-strategy/        golden master and comparison testing guidance
06-migration-workflow/      endpoint migration process and review checklists
07-ai-assisted-workflow/    conservative AI prompt library and usage rules
08-diagrams/                Mermaid-based architecture and migration flow diagrams
09-linkedin-article/        sanitized notes for future public storytelling
templates/                  reusable templates for execution artifacts
```
