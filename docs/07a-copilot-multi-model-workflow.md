# Technology-Agnostic Copilot Multi-Model Workflow

Use this optional local VS Code workflow to separate planning, implementation, test design and
independent review. Quality is an acceptance condition; lower model cost is an optimization.
The engineering workflow applies to new features, defect fixes, refactoring and migrations in any
language, framework or runtime. Only the adapter (agent file format, tools and model selection) is
specific to GitHub Copilot in VS Code. Repository conventions and verified commands supply the
technology-specific details; a Factory profile or implementation pack is not required.

When used for modernization, also follow the [modernization core](00-technology-agnostic-core.md)
and selected profiles. Their evidence, recovery and owner-approval gates remain mandatory.

## Reusable assets

Copy and adapt the [agent bundle](../templates/copilot-multi-model/README.md) into the private
repository that owns the implementation. Keep completed task briefs, actual model assignments,
fixtures and evidence in that repository. The public bundle contains neutral instructions and
model placeholders, not a particular team's account settings or application commands.

| Role | Model policy | Tools and responsibility |
| --- | --- | --- |
| orchestrator | Strong reasoning model | Read, search, inspect changes, delegate approved stages |
| implementer | Capable economical coding model | Read, edit and run the project's applicable checks |
| test-writer | Capable economical coding model | Read, write behavioral tests and verify the harness |
| reviewer | Strong model; optionally a different family | Independently inspect requirements, diff and evidence; no editing or terminal |

Start with a capable coding model for workers. Evaluate smaller models on representative synthetic
tasks before adopting them. Neither price, model family nor a successful build proves quality.
Do not use Auto for architecture decisions or final review when explicit model control is required.

## Install and bind models

1. Open the target repository in VS Code with Copilot Chat enabled. Check the installed versions,
   available custom agents, subagent tool, handoffs and account model picker. The reference format
   was checked against VS Code 1.136.1 / Copilot Chat 0.64.1; other installations need validation.
2. Copy the four `.agent.md` files from the bundle to the target's `.github/agents/`. Resolve naming
   conflicts deliberately. Merge the bundle's common instructions with existing
   `.github/copilot-instructions.md`; do not overwrite existing migration, security or diagram rules.
3. Fill the [project context](../templates/copilot-multi-model/project-context.md) and copy it to
   `.github/copilot-project-context.md`. Record repository conventions, approved working scope and
   actual validation commands. Include profiles only when used. Mark inapplicable gates with a
   rationale; do not require a compiler, HTTP API, database or legacy system for every project.
   Derive commands from the repository rather than assuming a package manager or test framework.
4. In each agent header, replace the commented model placeholder using **Ctrl+Space** completion
   after `model:`. Select names offered by this installation and confirm account access. Use a YAML
   array for an ordered availability preference. Never use an API model ID as an assumed display name.
5. Keep strong models in the orchestrator/reviewer lists and appropriate coding models in worker
   lists. After all four assignments are valid, set `disable-model-invocation: false` for implementer,
   test-writer and reviewer. Keep it `true` for orchestrator and keep workers' `agents: []`.
6. Open **Chat: Open Customizations**, then Chat **Diagnostics** to check loaded files. Verify the
   tools in the configuration UI: unavailable tool names can be ignored by VS Code. If completion
   or a tool differs, update the template in the target; do not widen access to all tools as a fix.
7. Ask orchestrator to delegate a short read-only review. Inspect the actual subagent model and tool
   activity in the session. Check an editing worker with a small synthetic task before real work.
   Static YAML validation does not prove runtime routing, model access or command execution.

The placeholder templates are usable manually after selecting a model in chat, but automatic worker
invocation is initially disabled. An omitted `model` uses the current selection; it is not an
economical-model default. Handoff buttons use `send: false` so the user can inspect the next request.

## Dynamic model availability and escalation

VS Code accepts an ordered model list and selects the first available entry. This addresses model
availability; it does not select the best new model, compare cost or upgrade after an incorrect result.
New models must be evaluated and added deliberately. Record assignment date and review criteria in
the private project context. Recheck after model retirement, account-policy or extension changes.

If no configured model is available, correct the assignment before continuing. Do not assume the
Markdown instructions enforce a hard runtime restriction against platform fallback. When metadata
is available, verify the selected model; an agent should not invent its own runtime identity.

When a worker cannot reliably resolve a problem, preserve the reproducer, failed approaches and open
question, then use a stronger model. For automated subagents, update that worker's `model` preference
before retrying; changing only the parent chat model does not override a worker's explicit assignment.
For manual work, select the worker and stronger model and verify the selection before sending.
Restore the normal preference after the difficult task. Never repeat speculative patches for economy.

When also using the Factory, these local `.agent.md` preferences are separate from its
[model catalog and routing](../factory/runtime-profiles/hybrid-wsl-v1/README.md).
They do not configure its controller, providers, budgets or cloud workers. Configure each runtime
through its own contract; do not imply that a Copilot display name is a Factory provider ID.

## Workflow and quality gates

For a small, understood, low-risk change, invoke implementer directly with relevant checks. A one-line
authorization, serialization or data change can still be high risk and require the full workflow.

For a substantial or high-risk change:

1. Orchestrator establishes the starting state, project conventions, requirement, dependencies, risks,
   acceptance criteria and concise plan. The owner approves new high-risk decisions before edits.
   Existing explicit authorization does not need repeated approval.
2. Test-writer derives a risk-based strategy from acceptance criteria and relevant existing behavior,
   using synthetic or approved sanitized fixtures and reproducible commands. For new functionality,
   requirements define expected behavior; a legacy baseline is not required. Apply the additional
   pre-implementation migration gate below only when migrating or replacing existing behavior.
3. Implementer performs one agreed stage. Editing workers run sequentially and preserve unrelated
   working-tree changes. Orchestrator checks each stage against its acceptance criteria.
4. Workers run the project's applicable checks on the final changed inputs. Preserve
   accepted tests as regression protection; add a reproducer before fixing a discovered defect.
5. Reviewer independently inspects the actual diff, relevant surrounding code and test evidence
   against the original requirement. Missing evidence is a gap, not a pass. Route fixes to workers.
6. After at most two unsuccessful implementation-review cycles, escalate to an owner or stronger
   diagnosis. Stop earlier if another attempt produces no new evidence. The limit never accepts failure.
7. Orchestrator reports acceptance status, evidence, warnings and unresolved risks. Architecture,
   contract, integration, recovery and publication controls remain required where applicable.

### Additional gates for migration or compatibility work

When migrating existing behavior under this playbook, require reviewed legacy-baseline tests and
a controlled known-bad harness demonstration before replacement implementation. Orchestrator asks
reviewer to assess that evidence first. Missing required baseline access or unreliable comparison
is a gate failure to resolve. New features, routine maintenance and documentation-only tasks do not
inherit this legacy prerequisite. Other project rules may independently require pre-implementation review.

For behavioral compatibility across any source/target pair, cover null versus missing versus empty, numeric/string coercion, dates,
time zones, decimals, ordering, paging, validation, authorization, errors and write effects as relevant.
Manually maintained interface documentation is supporting evidence, not automatically the behavior
source of truth. Apply only relevant checks; not every workload has HTTP responses or a database.
Classify mismatches as probable regression, existing legacy defect, documentation difference,
intentional approved behavior change or decision required. Follow
[canonical comparison](05b-canonical-response-comparison.md) for normalization and approved differences.
Never duplicate live write side effects for shadow comparison; preserve one authoritative writer.

## Context, costs and permissions

Pass a bounded task brief: requirement, project conventions, approved decisions, relevant files, baseline,
acceptance criteria, test evidence, unresolved issues and retry count. Search narrowly first and
expand whenever correctness requires it. No fixed file cap or arbitrary limit on necessary tests.
Return concise evidence instead of whole logs, while retaining failure detail needed to reproduce it.
Reuse successful checks only while their inputs remain unchanged.

Measure cost or AI Credits per accepted task or migration slice alongside escaped defects, rework, coverage gaps and
elapsed time. Lower cost with worse results is not a successful optimization. Track input, output
and cache costs according to the current account plan; Markdown does not enforce spending limits.

Orchestrator has delegation but no direct editing or terminal. Delegating an edit still causes a
write. Reviewer has neither write tools nor delegation. Worker terminal access is broad; preserve
normal VS Code approvals. Test-only scope and retry limits are instructions, not filesystem or
execution sandboxes. Keep customer data in approved private workspaces and follow
[publication safety](10-publication-safety.md).

## References

- [VS Code custom agents and model lists](https://code.visualstudio.com/docs/agent-customization/custom-agents)
- [VS Code subagents](https://code.visualstudio.com/docs/agents/run/subagents)
- [Copilot model pricing](https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing)
