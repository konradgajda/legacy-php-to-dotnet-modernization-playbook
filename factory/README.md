# Factory Profile and Job Contracts

The modernization method separates a stable kernel from replaceable source, target, and optional
platform profiles. Its runtime and governance envelope are reusable for other delivery jobs only
when those jobs select their own implementation pack and quality contract.

## Factory Layers

| Layer | Responsibility | Example |
| --- | --- | --- |
| Kernel | Technology-independent method, evidence, decisions, gates, and learning | Capability slices and known-bad test proof |
| Source profile | Rules for discovering and observing one legacy technology family | PHP legacy source |
| Target profile | Architecture and implementation rules for one target technology family | ASP.NET Core with EF Core |
| Platform profile | Approved realization of artifact delivery, configuration, rollout, rollback, and operational evidence | Kubernetes with Helm |
| Implementation pack | Executable workflow that applies selected profiles to one migration shape | PHP Web API to ASP.NET Core |

An implementation pack may provide scripts, schemas, templates, harnesses, and agent workflows.
It must reference the kernel and selected profiles rather than redefine the universal method. Keep
workload-specific assumptions inside the pack so future event-driven, batch, desktop, React, or
Angular migration packs can evolve independently.

Implementation packs define the commands and evidence a solution must produce. They do not assume
that the solution team owns enterprise pipelines, infrastructure, hosting, or production access.
When those responsibilities belong to another team, record the owner, service-management request,
required checks, target environment, and acceptance evidence without embedding organization-specific
pipeline or infrastructure choices in the reusable pack.

## Factory Job Request Contract

The [Factory Job Request](templates/factory-job-request.md) is the workload-neutral execution
envelope. It records the job and implementation-pack version, private workspaces, authorized source
materials and templates, data policy, bounded tasks, deterministic gates, autonomy, protected
actions, outputs, and model-selection policy. Validate it with:

```bash
python3 scripts/validate_factory_job.py /private/path/factory-job.yaml
```

This makes the runtime reusable without pretending every job is a migration. A modernization job
selects migration profiles and evidence controls. A greenfield website selects a website pack with
content authority, template licensing, design, accessibility, visual-regression, and publication
controls. The [synthetic website request](templates/factory-job-request.website.example.yaml) and
[contract-pilot website pack](implementation-packs/greenfield-website-v1/README.md) demonstrate the
separation.

## Migration Request Context Contract

Before invoking an implementation pack, the owner creates one versioned request context that records
the desired outcome, business domains, workspace boundaries, selected profiles, authoritative
context, data classification, model-routing policy, autonomy envelope, bounded tasks, quality gates,
human approvals, stop conditions, and required outputs.

The request context is the execution contract, not a large prompt. It points to the selected
implementation pack's private technical input rather than embedding every workload-specific field
in the technology-neutral core. A slice and every command-derived evidence receipt retain the
request ID and revision so results can be traced to the exact approved instructions.

Use the [request-context form](templates/migration-request-context.md), keep completed owner input in
the authorized migration workspace, and validate it with:

```bash
python3 scripts/validate_request_context.py /absolute/path/to/migration-request.yaml
```

For bounded unattended work, validation rejects blocking decisions, unapproved processing or cloud
use, missing budgets, unsafe writes, missing stop conditions, and implementation authority without
reviewed testability and design evidence. Validation does not grant access or approve protected actions.

The mature executable migration pack is [PHP Web API to ASP.NET Core](implementation-packs/php-webapi-to-aspnet-core/README.md).

## Migration Kernel

The kernel owns technology-independent rules:

- Stable migration, behavior, evidence, decision, deviation, and learning identifiers.
- Risk classification, fit-gap, traceability, quality gates, and ownership.
- Contract, differential, integration, security, operational, and recovery evidence.
- Pre-implementation testability, characterized legacy baselines, negative harness checks, and regression retention.
- Git-backed change traceability, reviewable checkpoints, and starting-revision records.
- Controlled transition, rollback, reconciliation, soak, and decommissioning.
- Evidence-to-control learning and periodic integration and optimization reviews.

Kernel changes affect the method and require impact assessment across all profiles.

## Source Profile Contract

A source profile must define:

- Profile ID, version, and compatible kernel versions.
- Supported languages, runtimes, frameworks, products, and deployment models.
- Discovery commands and read-only extractors.
- Routes, screens, jobs, queues, files, schemas, integrations, and configuration surfaces.
- Source-specific type, serialization, data, transaction, session, security, and runtime semantics.
- Behavior-capture and evidence mechanisms.
- Known blind spots, prohibited operations, and required human review.
- Synthetic fixtures and publication-safety rules.

Source profiles describe how to observe the legacy system. They do not prescribe the target architecture.

## Target Profile Contract

A target profile must define:

- Profile ID, version, and compatible kernel versions.
- Supported runtime and framework versions, plus platform constraints when the profile selects them.
- Architectural responsibilities and dependency rules.
- Golden solution or equivalent representative implementation.
- Interface, data, security, observability, configuration, and recovery conventions.
- Required tests, analyzers, architecture validators, locally executable commands, and expected enterprise checks.
- Deployment, hosting, and environment requirements, or an explicit contract for externally owned platform realization and acceptance evidence.
- Compatibility-boundary rules and removal requirements.
- Upgrade, adoption, rollback, and deprecation policy.

Target profiles describe how replacement capabilities are integrated. They do not redefine observed source behavior.

## Platform Profile Contract

A platform profile is optional until a migration selects a delivery platform. When selected, it must define:

- Profile ID, version, compatible kernel versions, selection timing, and `fit`, `adapt`, or `reject` outcomes.
- Required owner approval and the boundary between solution-team and platform-team responsibilities.
- Deployable artifact identity, immutability, provenance, retention, and promotion rules.
- Configuration and secret-reference contracts without embedding environment values or credentials.
- Deployment packaging, rendering, validation, policy, health, rollout, and rollback requirements.
- Environment promotion, approval, separation-of-duties, and failure-stop rules.
- Observability, smoke, recovery, and acceptance evidence required for each promotion.
- Known fit-gaps, prohibited assumptions, upgrade policy, and organization-private inputs.

Platform profiles describe required delivery behavior and evidence. Public profiles must not contain
real pipeline URLs, hosts, registries, clusters, namespaces, identities, vaults, project codes, or
completed organization-specific values. An externally owned platform implementation remains a
governed handoff until its acceptance evidence is recorded.

## Factory Runtime Profile Contract

A factory runtime profile is separate from the migrated application's target and delivery profiles.
It describes how validated owner requests become bounded agent tasks and evidence. A runtime profile
must define:

- Control-plane and execution-plane placement, trust boundaries, and communication.
- Request admission, state transitions, dependency scheduling, budgets, retries, and stop behavior.
- Local and cloud model adapters with data-policy and cost enforcement.
- Owner-preferred models, task overrides, verified time-bounded promotions, current catalog checks,
  capability filtering, fallbacks, and normalized cost ceilings.
- Least-privilege workspace, command, URL, secret, and MCP access.
- Worktree isolation, deterministic gates, evidence receipts, audit events, and human decisions.
- Recovery after process, model, network, or worker failure.
- Maturity limit and exit evidence required before increasing autonomy or concurrency.

n8n, a model server, a vector database, and MCP servers are optional runtime components rather than
sources of truth. The request schema, implementation pack, target profile, tests, and recorded
evidence remain authoritative. Retrieval infrastructure is enabled only after measured need and
approved classification, revision, retention, and deletion rules.

Model availability and price are runtime facts, not stable playbook constants. Keep the completed
[model catalog](schemas/model-catalog.schema.json) in the private intake workspace, source its values
from the provider view available to the owner, set an expiry, and record the effective model and
promotion in every receipt.

## Slice Profile Selection

Every migration slice records:

- Migration kernel and version.
- Source profile and version.
- Target profile and version.
- Platform profile and version, or the explicit decision that none is selected yet.
- Any approved profile deviations.
- Starting revision, test-assets revision, and implementation review reference.
- Evidence and factory-asset versions used for promotion.

Do not silently upgrade in-flight slices. Assess changed rules, regenerate deterministic assets where appropriate, run the required regression set, and record adoption or an approved deferral.

## Adding a Technology Pair

1. Reuse the kernel, templates, stable IDs, evidence model, and gates.
2. Build and validate the source profile against representative legacy applications.
3. Build a target profile with a golden implementation and executable validators.
4. Map source evidence into technology-neutral slice specifications.
5. Pilot the pair on a small representative walking skeleton that exercises the important profile risks.
6. Convert pilot findings into versioned profile or kernel controls.

The current reference target profile is [ASP.NET Migration v1](profiles/aspnet-migration-v1/target-profile.yaml).
The optional [Kubernetes and Helm platform profile](platform-profiles/kubernetes-helm-v1/README.md)
demonstrates an organization-neutral delivery contract. PHP discovery examples currently live in
the assessment, API, layer-by-layer, and AI-assisted chapters and can be extracted into a
machine-readable source profile as the factory evolves.

The pilot [Hybrid WSL Factory Runtime](runtime-profiles/hybrid-wsl-v1/README.md) demonstrates an
organization-neutral local control plane, isolated execution plane, local/cloud routing, and
deterministic gate worker. It is intentionally limited to assisted Stage 2 operation until synthetic
and private pilots demonstrate the Stage 3 unattended exit criteria.

The assisted [Portable Cloud Factory Runtime](runtime-profiles/portable-cloud-v1/README.md) reuses
the same contracts for rare managed-laptop work without a local GPU or local model. Credentials and
private run artifacts may use an owner-approved protected D: drive outside the public playbook tree.
