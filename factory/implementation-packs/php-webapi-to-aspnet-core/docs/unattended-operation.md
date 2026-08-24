# Agent-Executed Operation With Human-Governed Gates

## Owner Input

The migration owner first creates and reviews the neutral migration request context. It records the
objective, domains, workspace boundaries, data and cloud policy, profiles, bounded tasks, autonomy,
time/cost/retry budgets, deterministic gates, protected actions, stop conditions, and morning-report
contract. The pack-specific `migration-input.json` then supplies only technical information this
implementation pack cannot safely infer:

- Absolute legacy and target repository paths.
- Local API URLs and start commands.
- Local Docker Compose database definitions.
- Versioned Swagger/OpenAPI/controller-derived contract artifacts, always marked as hypotheses
  requiring runtime confirmation.
- The pinned database-first provider, exact discovery scaffold command, selected objects, and an
  analysis output directory outside target projects.
- Exact LINQPad characterization, known-bad, and parity commands.
- Controller/capability review groups and their cumulative regression commands.
- Environment-variable prefixes for credentials; never credential values.
- Sanitized IDs, payloads, files, and expected business examples.
- Approval for deliberate contract changes or destructive operations.

Copy the neutral request example and `templates/migration-input.example.json` into the authorized
workspace, complete both, link the technical input to the request ID/revision/maximum phase, and run
from the playbook root:

```bash
PACK=factory/implementation-packs/php-webapi-to-aspnet-core
python3 scripts/validate_request_context.py /absolute/path/to/migration-request.yaml --check-paths
python3 "$PACK/scripts/migration_factory.py" validate /absolute/path/to/migration-input.json
python3 "$PACK/scripts/migration_factory.py" bootstrap /absolute/path/to/migration-input.json
python3 "$PACK/scripts/migration_factory.py" new-slice /absolute/path/to/migration-input.json \
	--id locations-read --method GET --route /locations --capability "Read locations"
python3 "$PACK/scripts/migration_factory.py" run-stage /absolute/path/to/migration-input.json \
  --slice locations-read --stage persistence-discovery
python3 "$PACK/scripts/migration_factory.py" run-stage /absolute/path/to/migration-input.json \
  --slice locations-read --stage legacy-characterization
python3 "$PACK/scripts/migration_factory.py" run-stage /absolute/path/to/migration-input.json \
  --slice locations-read --stage known-bad
# Complete architecture options, plans, and review.
python3 "$PACK/scripts/validate_slice.py" migration/slices/locations-read --phase design
python3 "$PACK/scripts/migration_factory.py" scaffold-target /absolute/path/to/migration-input.json --slice locations-read
```

The agent derives routes, scenarios, DTOs, application ports, EF access, mappings, and tests
from legacy code plus observed local behavior. It works endpoint by endpoint and records progress
under `migration/slices/`. Bootstrap creates no target code. Slice creation seeds the matching
read/write LINQPad harness under `migration/harnesses/` and creates the legacy analysis, LLD,
working ADR, implementation plan, observability plan, design review, quality budget/results,
evidence manifest, and lesson record.

The agent may scaffold target code only after the design gate passes. Intentional omissions are
approved deferred capabilities, not hidden gaps: each has an owner, target stage, review date,
safeguards, monitoring, and acceptance criteria.

## Hybrid Model Policy

The request context assigns roles, not unrestricted authority, to the local worker and cloud
supervisor. Local execution is preferred for approved, repetitive discovery, characterization,
implementation, refactoring, and evidence work. Cloud consultation is limited by classification,
redaction policy, approved roles, escalation triggers, attempt count, and cost. Deterministic tools
establish build, test, diff, scan, and benchmark facts. Business ambiguity or new authority returns
to the owner.

For `bounded-overnight`, every write occurs in an isolated worktree. The run stops at its declared
maximum phase and cannot merge, deploy, cut over traffic, mutate production data, enter a secret,
approve a contract change, or perform a destructive operation.

## Local Docker Policy

- Every database and both APIs must resolve to localhost or a declared local Docker network.
- Database credentials come from environment variables or ignored Compose `.env` files.
- The agent may start declared Compose services and wait for health.
- Write scenarios require `allowDatabaseWrites=true` and `restoreAfterWriteScenarios=true`.
- Harnesses snapshot all affected state, restore it in `finally`, and verify restoration.
- Never point a write harness at production, shared acceptance, or an unclassified database.

## Behavioral Evidence

Each endpoint receives a happy/unhappy scenario catalog. Cases come from route constraints,
branches, validations, SQL outcomes, auth, errors, malformed inputs, missing data, concurrency,
dependency failures, and supplied fixture examples.

LINQPad evidence includes:

- HTTP method/path, status, content type, body, and elapsed time.
- Canonical and raw comparisons where relevant.
- Source database state used to build each request.
- Database/file/external side-effect state before and after each call.
- `match`, `approved delta`, or `mismatch` classification.
- A decision ID and expected statuses for every approved delta.
- A persisted JSON report suitable for review and CI ingestion.

Visual LINQPad output is useful during investigation but is not sufficient evidence by itself.
Every path declared in the slice evidence manifest must resolve to a persisted file inside the
slice. Promotion evidence is created by executing commands through `record_evidence.py`, not by
typing success values into JSON. Each receipt records the command, exit code, timestamps, pack and
profile versions, revisions, output hash, and requested artifact hashes:

```bash
python3 scripts/record_evidence.py migration/slices/<slice-id> \
  --name architecture -- \
  python3 scripts/validate_architecture.py . --strict-warnings
```

Run scaffold validation immediately after creation and completion validation at the gate:

```bash
python3 scripts/validate_slice.py migration/slices/<slice-id> --phase scaffold
python3 scripts/validate_slice.py migration/slices/<slice-id> --phase design
python3 scripts/validate_slice.py migration/slices/<slice-id> --phase complete
```

## Iteration

The agent adds a reproducing target test for each mismatch, repairs the smallest owning layer,
reruns focused tests, then reruns the differential harness. A slice is complete only with zero
unapproved mismatches, matching side effects, restored fixtures, passing architecture validation,
and recorded release/rollback evidence.
