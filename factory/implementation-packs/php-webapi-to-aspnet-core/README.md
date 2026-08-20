# PHP Web API to ASP.NET Core Implementation Pack

This implementation pack applies the [modernization kernel](../../../docs/00-technology-agnostic-core.md)
to bounded PHP HTTP API capabilities implemented in ASP.NET Core, with optional EF Core persistence.
It contains the executable slice workflow, planning artifacts, validation gates, parity harnesses,
and target scaffolding needed to move from characterized legacy behavior to reviewed implementation.

The pack is intentionally narrower than the playbook. Its HTTP, PHP, ASP.NET Core, EF Core, Docker,
and LINQPad choices are replaceable implementation details, not universal modernization rules.
Future event-driven or UI migration packs should reuse the kernel and define their own workload
contracts, profiles, harnesses, and target-specific validators alongside this directory.

## Quick Start

Run these commands from this implementation-pack directory:

```bash
INPUT=/absolute/path/to/authorized-workspace/migration-input.json
TARGET=/absolute/path/to/target-repository
cp templates/migration-input.example.json "$INPUT"
python3 scripts/migration_factory.py validate "$INPUT"
python3 scripts/migration_factory.py bootstrap "$INPUT"
python3 scripts/migration_factory.py new-slice "$INPUT" \
	--id locations-read --method GET --route /locations --capability "Read locations"
python3 scripts/validate_slice.py "$TARGET/migration/slices/locations-read" --phase scaffold
# Characterize behavior, prove known-bad detection, compare designs, and obtain review.
python3 scripts/validate_slice.py "$TARGET/migration/slices/locations-read" --phase design
python3 scripts/migration_factory.py scaffold-target "$INPUT" --slice locations-read
```

`bootstrap` creates or adopts an analysis workspace; it creates no target implementation projects.
Automatic scaffolding is available only after the design gate approves an exact profile fit.
Keep `migration-input.json` with the authorized migration workspace, not in this public playbook.

## Method And Profile Relationship

1. Follow the technology-agnostic kernel for risk, evidence, fit-gap, traceability, recovery, and learning.
2. Use `profiles/php-legacy-source-v1.yaml` to discover and characterize the PHP source.
3. Evaluate `profiles/aspnet-core-ef-v1.yaml` as `fit`, `adapt`, or `reject` after legacy analysis.
4. Apply the [migration workflow](docs/migration-workflow.md) one capability slice at a time.

The bundled `aspnet-core-ef-v1` profile is the stricter Web API and EF specialization used by this
pack. It does not silently replace the playbook's more general `aspnet-migration-v1` starter profile.
The slice records which profile it selected and any approved deviations.

## Assets

| Asset | Purpose |
| --- | --- |
| `profiles/` | Bundled PHP source and ASP.NET Core Web API target profiles |
| `docs/architecture.md` | Evidence-led target architecture and ownership rules |
| `docs/migration-workflow.md` | End-to-end capability-slice implementation sequence |
| `docs/unattended-operation.md` | Owner inputs and autonomous operating boundaries |
| `docs/quality-and-security.md` | Code, parity, security, observability, and performance gates |
| `docs/implementation-lessons.md` | Reusable controls derived from implementation evidence |
| `docs/implementation-assessment.md` | Current strengths, gaps, ownership, and priorities |
| `templates/` and `schemas/` | Migration input, design, evidence, quality, and lesson records |
| `scripts/migration_factory.py` | Input validation, bootstrap, slice creation, and approved scaffolding |
| `scripts/validate_slice.py` | Scaffold, design, and completion evidence gates |
| `scripts/validate_architecture.py` | ASP.NET Core dependency and anti-pattern checks |
| `target-controls/` | Instructions, agent, skill, and parity assets copied into generated targets |

## Delivery Ownership

The solution team remains responsible for migration design, implementation, executable local checks,
and evidence that the code is ready to enter the enterprise delivery process. CI/CD pipelines,
infrastructure, hosting, credentials, and environment access may be owned by platform or operations
teams. Record those dependencies and their service-management references in the slice; do not invent
or embed organization-specific Azure, Kubernetes, or other deployment definitions in this reusable pack.

Externally owned automation does not remove a quality requirement. The corresponding command and
expected result must remain reproducible locally or through the approved enterprise service, with the
owner and pending acceptance evidence visible until it is available.

Follow the playbook's [publication safety rules](../../../docs/10-publication-safety.md) before
publishing changes to the pack.