# Migration Request Context Form

Use this form to turn owner intent into a validated execution contract before a manual, assisted,
or bounded unattended factory run. The canonical machine-readable structure is defined by
[`migration-request-context.schema.json`](../schemas/migration-request-context.schema.json), and the
synthetic [`migration-request-context.example.yaml`](migration-request-context.example.yaml) shows
all fields together.

Copy the YAML example into the authorized migration workspace. Never complete this form in the
public playbook, and never put credentials, customer data, production payloads, private topology,
or organization-owned source into it.

## Owner Form

### 1. Request and objective

- Request ID, title, owner role, requested mode, and date.
- Selected implementation pack, version, and its private technical input file.
- Migration shape, desired outcome, compatibility strategy, explicit scope, and exclusions.
- Measurable success criteria and modernization value targets: compatibility, modularity,
  performance, scalability, maintainability, operational complexity, cost of change, and evolvability.

### 2. Business domains and tasks

- Domain IDs, neutral names, descriptions, priorities, capabilities, and owner roles.
- A small dependency-aware task list; one task has one bounded capability, file scope, phase limit,
  risk, dependencies, and falsifiable completion criteria.
- For a first pilot, choose a representative vertical slice rather than the easiest endpoint.

### 3. Workspaces and authoritative context

- Legacy, target, harness, evidence, and documentation workspace roots.
- Local, WSL, or approved SSH transport, read/write mode, allowed paths, and starting revisions.
- Versioned profiles and approved deviations.
- Authoritative code, runtime evidence, contracts, tests, ADRs, fixtures, and documentation with
  revisions, classification, precedence, and cloud policy.

### 4. Data and model routing

- Highest data classification, processing approval, production-data rule, retention, and secret source.
- Exact cloud policy: forbidden, metadata only, redacted, or explicitly approved.
- Local-worker roles and cloud-supervisor roles, attempt limits, context policy, and escalation triggers.
- Prefer deterministic tools for facts that builds, tests, analyzers, diffs, and benchmarks can establish.

### 5. Autonomy envelope

- Maximum phase, autonomy level, isolation mechanism, task count, duration, retries, and cloud cost.
- Allowed command prefixes, writable paths, dirty-worktree policy, and independent-failure policy.
- Explicit prohibited actions and protected human decisions.
- Bounded overnight writes use isolated worktrees. Merge, deployment, cutover, production-data
  mutation, contract changes, and destructive changes remain human decisions.

### 6. Gates, stop conditions, and outputs

- Each required gate has a local command or governed external handoff and explicit acceptance criteria.
- Implementation or review-ready work requires a reviewed test strategy, controlled known-bad
  detection, and approved design-gate evidence before the run starts.
- Blocking unknowns are resolved before unattended work. A non-blocking unknown has an owner,
  review date, and safe fallback.
- The run stops on missing baselines, nondeterminism, missing secrets or permissions, contract or
  destructive changes, profile conflicts, business decisions, budget exhaustion, retry exhaustion,
  scope violations, or unapproved cloud context.
- The morning report includes task state, worktrees, changed files, gates, mismatches, evidence,
  elapsed time, retries, model usage, cost, and decisions for human review.

## Validation

From the playbook root:

```bash
python3 scripts/validate_request_context.py /absolute/path/to/migration-request.yaml
```

Add `--check-paths` only in the authorized execution environment where declared local workspace and
implementation-pack input paths are expected to exist:

```bash
python3 scripts/validate_request_context.py /absolute/path/to/migration-request.yaml --check-paths
```

Validation means the request is structurally and semantically ready for its declared autonomy
envelope. It does not grant infrastructure access, approve a contract change, or replace the
slice-level testability and design gates.
