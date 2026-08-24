# PHP Web API to ASP.NET Core Implementation Pack

This implementation pack applies the [modernization kernel](../../../docs/00-technology-agnostic-core.md)
to bounded PHP HTTP API capabilities implemented in ASP.NET Core, with optional EF Core persistence.
It contains the executable slice workflow, planning artifacts, validation gates, parity harnesses,
and target scaffolding needed to move from characterized legacy behavior to reviewed implementation.

The operating model is **agent-executed migration with human-governed decision gates**. After the
owner approves the contract, safety boundaries, and architecture, an agent can execute repeatable
work without repeated prompting. It must still stop at deliberate contract changes, destructive
operations, unresolved fit-gaps, and acceptance decisions.

The pack is intentionally narrower than the playbook. Its HTTP, PHP, ASP.NET Core, EF Core, Docker,
and LINQPad choices are replaceable implementation details, not universal modernization rules.
Future event-driven or UI migration packs should reuse the kernel and define their own workload
contracts, profiles, harnesses, and target-specific validators alongside this directory.

## Quick Start

Run these commands from the playbook root. Keep both completed input files in the authorized
migration workspace, not in this public repository:

```bash
PACK=factory/implementation-packs/php-webapi-to-aspnet-core
REQUEST=/absolute/path/to/authorized-workspace/migration-request.yaml
INPUT=/absolute/path/to/authorized-workspace/migration-input.json
TARGET=/absolute/path/to/target-repository
python3 -m pip install --requirement "$PACK/requirements.txt"
cp factory/templates/migration-request-context.example.yaml "$REQUEST"
cp "$PACK/templates/migration-input.example.json" "$INPUT"
# Complete and review both files, then validate the owner contract before pack-specific input.
python3 scripts/validate_request_context.py "$REQUEST" --check-paths
python3 "$PACK/scripts/migration_factory.py" validate "$INPUT"
python3 "$PACK/scripts/migration_factory.py" bootstrap "$INPUT"
python3 "$PACK/scripts/migration_factory.py" new-slice "$INPUT" \
	--id locations-read --method GET --route /locations --capability "Read locations"
python3 "$PACK/scripts/validate_slice.py" "$TARGET/migration/slices/locations-read" --phase scaffold
# Generate the quarantined discovery ORM snapshot, characterize behavior, and prove known-bad detection.
python3 "$PACK/scripts/migration_factory.py" run-stage "$INPUT" --slice locations-read --stage persistence-discovery
python3 "$PACK/scripts/migration_factory.py" run-stage "$INPUT" --slice locations-read --stage legacy-characterization
python3 "$PACK/scripts/migration_factory.py" run-stage "$INPUT" --slice locations-read --stage known-bad
# Compare designs and obtain review.
python3 "$PACK/scripts/validate_slice.py" "$TARGET/migration/slices/locations-read" --phase design
python3 "$PACK/scripts/migration_factory.py" scaffold-target "$INPUT" --slice locations-read
```

`bootstrap` creates or adopts an analysis workspace; it creates no target implementation projects.
Automatic scaffolding is available only after the design gate approves an exact profile fit.
The request context is the owner-level execution contract. `migration-input.json` supplies the
pack-specific local endpoints, repositories, databases, fixtures, and harness and references the
validated request ID, revision, and maximum phase.
It also records versioned Swagger/OpenAPI/controller contract hypotheses, the exact database-first
discovery command and quarantined output, executable characterization/known-bad/parity commands,
and cumulative controller/capability review groups.

`run-stage` sets `FACTORY_STAGE_RESULT_PATH`. Characterization, known-bad, and parity commands must
write their machine-readable stage result there. Parity closes only when every executed case is an
exact match or approved delta and the parsed report contains zero unapproved HTTP/database/side-effect
mismatch and zero reset failure. Mutating scenarios cannot use empty T0/T1/cleanup assertions.

## Method And Profile Relationship

1. Follow the technology-agnostic kernel for risk, evidence, fit-gap, traceability, recovery, and learning.
2. Use `profiles/php-legacy-source-v1.yaml` to discover and characterize the PHP source.
3. Evaluate `profiles/aspnet-core-ef-v1.yaml` as `fit`, `adapt`, or `reject` after legacy analysis.
4. Select an approved platform profile or record an explicit delivery handoff before release work.
5. Apply the [migration workflow](docs/migration-workflow.md) one capability slice at a time.

The bundled `aspnet-core-ef-v1` profile is the stricter Web API and EF specialization used by this
pack. It does not silently replace the playbook's more general `aspnet-migration-v1` starter profile.
The slice records which profile it selected and any approved deviations.

## Capabilities And Current Implementations

Keep required capabilities stable while allowing pack tools to be replaced deliberately.

| Required capability | Current pack implementation |
| --- | --- |
| Differential HTTP and side-effect execution | LINQPad harnesses |
| Local dependency environment | Docker Compose definitions supplied by the owner |
| Target scaffolding | Bash, Python, and the .NET CLI |
| Static quality analysis | Sonar-compatible persisted results |
| Architecture enforcement | Profile-driven Python validator plus target tests |
| Agent operating instructions | Repository `AGENTS.md`, skill, and Copilot files |
| Command-derived promotion evidence | `record_evidence.py` receipts with output and artifact hashes |

These tools are choices of this implementation pack, not universal rules of the modernization kernel.

## Versioned Adoption

The pack identity and version are declared in `pack.json`. Bootstrap records the selected version
under `.migration-factory/pack.json` in the target and refuses to combine controls from different
versions. Preview an update before applying it:

```bash
python3 scripts/migration_factory.py upgrade "$INPUT"
python3 scripts/migration_factory.py upgrade "$INPUT" --apply
```

The first command emits a reviewable diff. `--apply` replaces only managed factory controls; target
implementation and migration evidence remain untouched. Re-run design and regression gates after a
profile or control upgrade, and record adoption or an approved deferral for in-flight slices.

## Assets

| Asset | Purpose |
| --- | --- |
| `profiles/` | Bundled PHP source and ASP.NET Core Web API target profiles |
| `../../platform-profiles/` | Optional organization-neutral delivery contracts, including Kubernetes with Helm |
| `../../templates/migration-request-context.*` | Neutral owner request form and synthetic example |
| `docs/architecture.md` | Evidence-led target architecture and ownership rules |
| `docs/migration-workflow.md` | End-to-end capability-slice implementation sequence |
| `docs/local-database-and-integration-workflow.md` | Local database-first, behavioral-test, container, and transitional-integration field workflow |
| `docs/unattended-operation.md` | Owner inputs and agent-executed operating boundaries |
| `docs/quality-and-security.md` | Code, parity, security, observability, and performance gates |
| `docs/implementation-lessons.md` | Reusable controls derived from implementation evidence |
| `docs/implementation-assessment.md` | Current strengths, gaps, ownership, and priorities |
| `templates/` and `schemas/` | Pack-specific migration input, design, evidence, quality, and lesson records |
| `scripts/migration_factory.py` | Input validation, bootstrap, slice creation, and approved scaffolding |
| `scripts/validate_slice.py` | Scaffold, design, and completion evidence gates |
| `scripts/validate_architecture.py` | ASP.NET Core dependency and anti-pattern checks |
| `scripts/record_evidence.py` | Executes checks and records versioned, hash-verified receipts |
| `scripts/learning_report.py` | Calculates defensible baseline-relative gain and aggregates reviewed lessons |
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

The optional [Kubernetes and Helm platform profile](../../platform-profiles/kubernetes-helm-v1/README.md)
captures reusable delivery invariants without supplying private pipeline or environment input. Its
presence is not platform approval; every migration records a workload-specific fit decision and owner.

Follow the playbook's [publication safety rules](../../../docs/10-publication-safety.md) before
publishing changes to the pack.
