# Migration Factory Profile Contract

The factory separates a stable modernization kernel from replaceable source and target technology profiles.

## Factory Layers

| Layer | Responsibility | Example |
| --- | --- | --- |
| Kernel | Technology-independent method, evidence, decisions, gates, and learning | Capability slices and known-bad test proof |
| Source profile | Rules for discovering and observing one legacy technology family | PHP legacy source |
| Target profile | Architecture and implementation rules for one target technology family | ASP.NET Core with EF Core |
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

The current executable pack is [PHP Web API to ASP.NET Core](implementation-packs/php-webapi-to-aspnet-core/README.md).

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

## Slice Profile Selection

Every migration slice records:

- Migration kernel and version.
- Source profile and version.
- Target profile and version.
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

The current reference target profile is [ASP.NET Migration v1](profiles/aspnet-migration-v1/target-profile.yaml). PHP discovery examples currently live in the assessment, API, layer-by-layer, and AI-assisted chapters and can be extracted into a machine-readable source profile as the factory evolves.
