# Copilot Instructions

Follow `/AGENTS.md`, `/docs/architecture.md`, and `/docs/migration-workflow.md`. Use
`/profiles/aspnet-core-ef-v1.yaml` only after legacy analysis selects it through a reviewed
fit/adapt decision. For implementation and review, also follow
`/.github/instructions/senior-expert-engineering.instructions.md`. For book, article, standard,
documentation, vector-database, or RAG work, follow
`/.github/instructions/governed-knowledge-retrieval.instructions.md`.

This repository and solutions generated from it use contract-first migration slices. Do not
start target implementation or generate target projects until the slice has a reviewed legacy
analysis, baseline, sanitized fixtures, repeatable test commands, demonstrated known-bad
detection, architecture decision, implementation plan, observability plan, and design approval.

Preserve documented wire behavior exactly unless an approved decision explicitly changes it.
Keep legacy quirks in `Compatibility`; never spread them through controllers, domain logic, or
persistence entities. Report unresolved architecture or parity fit-gaps instead of inventing a
dependency or silently normalizing behavior.

Treat intentional staged omissions as governed deferred capabilities. Require a decision ID,
reason, owner, target stage, review date, safeguards, monitoring, and acceptance criteria. An
approved deferred authentication or identity stage is not an instruction to implement it early.

When a user supplies legacy/target repositories or requests an endpoint migration, load the
`php-dotnet-migration` skill and operate incrementally from `migration-input.json`. Treat LINQPad
as an executable specification and retained regression suite. Use local Docker databases, HTTP
and database-state comparison, persisted evidence, and mandatory write-fixture restoration.

Keep `CompositionRoot` as the only project that wires persistence and integration implementations.
`Api` contains transport code and must not reference infrastructure projects. Record promotion
checks through `record_evidence.py`; editable Boolean fields are summaries, not sufficient proof.

Produce production-grade code as a senior .NET engineer. Apply `/AGENTS.md` anti-pattern rules,
document LLD/ADRs while implementing, convert lessons into factory controls, measure latency and
allocations, and enforce coverage, Sonar new-code, vulnerability, secret, and architecture gates.
Maintain `learning-records.json` as the searchable lesson index and calculate migration gain from
measured `factory-metrics.json` baseline/outcome data with `learning_report.py`. Never claim gain
without comparable scope or convert an unconfirmed correlation into a reusable rule.

If enterprise CI/CD, infrastructure, hosting, or environment access is externally owned, preserve
the required commands and evidence, record the owner and service-management request, and keep the
handoff visible. Do not generate speculative organization-specific deployment definitions.

Keep this reusable repository organization-neutral. Convert private implementation evidence into a
freshly written abstraction; do not include source-system names, identifiers, paths, internal URLs,
real data, logs, screenshots, or proprietary snippets. Run the publication validator before work
intended for a public remote.
