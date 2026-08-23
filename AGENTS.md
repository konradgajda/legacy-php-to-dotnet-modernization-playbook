# Repository Agent Guidance

This is a public, organization-neutral modernization playbook. Keep examples synthetic and follow [Publication Safety](docs/10-publication-safety.md).

Treat `docs/00-technology-agnostic-core.md` as the stable method and `factory/README.md` as the
request-context and profile contract. Apply technology-specific instructions only when that profile
is selected; do not generalize ASP.NET Core rules to unrelated target stacks.

For a PHP HTTP API to ASP.NET Core migration, use the executable implementation pack under
`factory/implementation-packs/php-webapi-to-aspnet-core/` and load the `php-dotnet-migration`
skill. Other workloads, including event-driven flows and UI migrations, require their own
implementation pack or an explicit fit-gap; do not force Web API assumptions onto them.

Before generating target implementation code, establish a reviewed test strategy against the legacy baseline and demonstrate that its harness detects a controlled known-bad result. Preserve accepted tests as regression controls and add a reproducing test before fixing a discovered defect. Keep Git changes small and reviewable, inspect existing status and diffs, and do not commit, rewrite history, or discard changes unless explicitly requested.

When generating or reviewing a target ASP.NET migration:

- For the ASP.NET Core reference profile, treat `factory/profiles/aspnet-migration-v1/target-profile.yaml` as the architecture source of truth.
- Keep controllers limited to HTTP binding, authorization, one application use-case invocation, and response translation.
- Put public request, response, and error DTOs in `Contracts`; never expose persistence entities.
- Keep `Application` and `Domain` independent of ASP.NET Core and EF Core.
- Keep EF Core, commits, and repository implementations in `Infrastructure.Persistence`.
- Put temporary legacy transport quirks in `Compatibility` with a migration ID, owner, test, and removal criterion.
- Preserve one authoritative writer during coexistence and never duplicate live write side effects for shadow validation.
- Stop and report a fit-gap when the profile does not cover a required dependency or pattern.
- Do not mark a migration complete until architecture, contract, integration, recovery, and publication-safety checks pass.
- Keep Mermaid diagrams theme-neutral: use renderer defaults, do not hard-code colors or themes, and express meaning in labels rather than color alone.

Do not place customer source, inventories, evidence, credentials, production-derived data, internal identifiers, or completed customer templates in this repository.

Use the local knowledge library selectively. Retrieve from it for architecture decisions, unfamiliar
patterns, security- or version-sensitive choices, disputed recommendations, and explicit research
requests. Skip retrieval for routine mechanical edits when authoritative project evidence and accepted
tests already determine the change. Treat retrieval latency as a cost: record it with the decision or
migration gain when material, and stop using retrieval in a workflow when repeated measurements show
no decision-quality or risk-reduction benefit.

Enterprise pipelines, infrastructure, hosting, and environment access may be owned by other teams.
Keep required commands and acceptance evidence explicit, record the owner and service-management
request, and do not invent organization-specific deployment assets when the selected profile does
not define them.
