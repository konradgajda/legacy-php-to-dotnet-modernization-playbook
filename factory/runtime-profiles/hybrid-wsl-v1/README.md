# Hybrid WSL Factory Runtime v1

This pilot runtime turns a validated Migration Request Context or Factory Job Request into bounded,
auditable task state.
It separates a local control plane from an isolated execution plane so the same public runtime can
be reused with private migration workspaces.

## Recommended Topology

```mermaid
flowchart LR
    Owner[Owner-reviewed request] --> N8N[n8n control plane]
    N8N --> Controller[Deterministic factory controller]
    Controller --> Local[Optional local support adapter]
    Controller --> Cloud[Approved cloud coding agent]
    Controller --> Worker[Isolated execution worker]
    Worker --> Legacy[Sources and templates: read-only]
    Worker --> Worktree[Target worktree: bounded writes]
    Worker --> Gates[Build, test, architecture, parity, security gates]
    Gates --> Evidence[Private receipts and morning report]
    Evidence --> Owner
```

Use the local WSL distribution for Docker Desktop, n8n, PostgreSQL/pgvector, Redis, the controller,
and optionally Ollama. Use a second WSL distribution with its own Docker engine and language SDKs
for private repositories, worktrees, implementation agents, databases, and deterministic gates.
WSL localhost forwarding can connect the planes on a single workstation, but bind every pilot
endpoint to loopback and require an authentication token before exposing a worker API.

The recommended initial routing keeps architecture and implementation on approved cloud coding
agents. Use a balanced coding model with medium reasoning for routine bounded implementation, and a
frontier coding model with high or greater reasoning for architecture, cross-cutting changes,
difficult diagnosis, security work, and final review. Keep one capable agent responsible for a task
from repository inspection through implementation and gate repair so design intent is not lost in a
handoff to a weaker worker.

A local model is optional support infrastructure, not an implementation or decision authority. A
12 GB NVIDIA GPU can run a quantized coding model, but limited context, throughput, and capability
make it unsuitable as the pilot's quality-critical brain. Restrict it to classification,
summarization, log reduction, context preparation, and evidence drafting. Its output must remain
advisory and reproducible or reviewed. Deterministic tools decide gate results.

For a general delivery job, the request may instead select `pinned`, `preferred-first`,
`cost-optimized`, or `quality-first`. The deterministic model router filters by required role,
capability, and requested reasoning effort, enforces the task ceiling, applies only verified active
promotions, and stops on stale pricing when `pricingFallback=stop`. The owner can override the
preferred model and reasoning effort per task.

## What This Pilot Implements

- A versioned runtime profile and pinned container versions.
- n8n main and queue worker processes backed by PostgreSQL and Redis.
- An optional GPU-backed Ollama service.
- A controller that admits only a schema-valid request from a read-only intake mount.
- Per-run immutable request copy, transactional SQLite state and audit events, task leases,
  idempotent dispatch/results, cloud-budget reservations, retries, recovery, and morning reports.
- A validated private model catalog and deterministic preferred/cost/quality router with expiring
  promotion windows.
- A worker CLI that executes only a named gate from a freshly validated request:
  `local-command` for deterministic checks and `github-publish` for controlled branch/commit/push
  with optional draft PR creation via `gh`. Callers cannot submit an arbitrary command.
- Governed pgvector ingestion and hybrid retrieval that remain disabled until a representative
  evaluation passes and the candidate chunk sets are explicitly promoted.

This is Stage 2, not yet Stage 3 overnight autonomy. Agent adapters, worktree lifecycle automation,
independent review, and the complete execution-to-report path must pass a synthetic pilot before
unattended multi-task execution is enabled.

## Control Plane Setup

Run in the local WSL distribution:

```bash
cd /absolute/path/to/playbook/factory/runtime-profiles/hybrid-wsl-v1
cp .env.example .env
chmod 600 .env
# Replace every placeholder and point the mounts at private directories.
docker compose config --quiet
docker compose up -d postgres redis factory-controller n8n-main n8n-worker
```

Open n8n only through `http://127.0.0.1:5678`. Create an HTTP Header credential for the controller:

```text
Authorization: Bearer <FACTORY_CONTROL_TOKEN>
```

The intake workflow calls `POST http://factory-controller:8080/v1/runs/admit` with:

```json
{"requestPath":"factory-job.yaml"}
```

The path is relative to `FACTORY_INPUT_DIR`; absolute paths and traversal are rejected. To reserve
the next dependency-ready task, call `POST /v1/runs/<run-id>/next` with a unique
`Idempotency-Key` header and:

```json
{"workerId":"execution-worker-1","leaseSeconds":300,"estimatedCloudAmount":0.25}
```

Use `estimatedCloudAmount: 0` for a local task. Cloud-routed tasks require a positive reservation;
dispatch stops before invocation when the remaining budget cannot cover it. The response contains
an `attemptId`. While the task is active, renew its lease through
`POST /v1/runs/<run-id>/tasks/<task-id>/heartbeat`, using a new idempotency key for every heartbeat:

```json
{"workerId":"execution-worker-1","attemptId":"<attempt-id>","leaseSeconds":300}
```

Submit the same `attemptId` with the bounded result to
`POST /v1/runs/<run-id>/tasks/<task-id>/result`. That request also requires an idempotency key.
Retry a network-failed request with the same key; do not reuse a key for a different logical
operation. An expired attempt cannot submit a result. Polling `next` recovers expired leases,
releases their cloud reservation, and either retries or fails the task according to its retry limit.

SQLite under `FACTORY_RUNS_DIR` is the transactional source of truth. Existing `state.json` and
`audit.jsonl` runs are imported on first startup. The controller regenerates those human-readable
projections and `morning-report.json`/`morning-report.md` after each state transition. Read the
current report through `GET /v1/runs/<run-id>/morning-report`. Do not put source code or credentials
in n8n execution data.

## Optional Local Support Model

Start Ollama only after the control plane is healthy:

```bash
docker compose --profile local-model up -d ollama
docker compose exec ollama ollama pull "${FACTORY_LOCAL_MODEL}"
docker compose exec ollama ollama run "${FACTORY_LOCAL_MODEL}" "Reply with LOCAL_MODEL_OK only."
```

The initial model download is large. Keep `OLLAMA_MAX_LOADED_MODELS=1` and do not run concurrent
local generations on a 12 GB GPU. Do not route `implementer`, `architecture-reviewer`,
`security-reviewer`, or release decisions to this adapter. An embedding model and pgvector indexing
are separate, optional changes requiring a retrieval evaluation and approved retention policy.

## Governed Knowledge Index

The PostgreSQL initialization creates provenance-aware `knowledge_sources`, `knowledge_chunks`,
`knowledge_citations`, and `knowledge_repository_references` tables. A paged chunk records both the
PDF page and printed page, plus its
chapter, section path, and paragraph. Source and chunk hashes bind every citation to one exact
edition and extraction. Existing PostgreSQL volumes do not rerun `init.sql`; apply the reviewed DDL
as an explicit migration before enabling knowledge ingestion on an existing runtime.

Keep completed manifests, extracted book text, embeddings, and citations in the authorized private
workspace. Validate them before database ingestion:

```bash
python3 scripts/validate_knowledge_bundle.py \
  --source /private/knowledge/source.yaml \
  --chunks /private/knowledge/chunks.jsonl \
  --repository-references /private/knowledge/repository-references.jsonl
```

Add `--citations /private/knowledge/citations.jsonl` after retrieval has produced citations.

The public templates under `factory/templates/knowledge-*` are synthetic. Unknown processing rights
prohibit embedding. Retrieval remains disabled until representative retrieval tests and the retention,
classification, and model policies are approved.

For repeatable local indexing, import `n8n/knowledge-indexing.workflow.json` and assign an HTTP
Header Auth credential with `Authorization: Bearer <KNOWLEDGE_WORKER_TOKEN>` to both request nodes.
Then start the optional `knowledge-index` profile. Only `knowledge-worker` receives the read-only
books mount; n8n receives aggregate progress and never book content:

```bash
docker compose --profile knowledge-index up -d knowledge-worker n8n-main n8n-worker
```

The private `knowledge-indexing.yaml` uses container paths: `/books` for the source and
`/knowledge-workspace` for output. Discovered repository references remain pending with retrieval
disabled until license review, explicit approval, and an immutable revision are recorded.
The base worker is CPU-compatible. Use `compose.knowledge-gpu.yaml` only after NVIDIA Container
Toolkit is installed and a container-level `nvidia-smi` check succeeds.

The additive retrieval migration is loaded automatically for a new PostgreSQL volume. Existing
volumes must apply `postgres/migrations/001-hybrid-knowledge-retrieval.sql` through the
implementation pack's `knowledge_retrieval.py initialize` command. It adds versioned chunk sets and
embeddings, GIN full-text and HNSW vector indexes, source freshness policy, retrieval audit records,
and a persisted evaluation gate; it does not rewrite existing chunks or private artifacts.

After import, evaluation, and explicit promotion, the owner can use the local browser UI at
`http://127.0.0.1:8770`. Start it with the private environment file, base Compose file, GPU overlay,
and `knowledge-retrieval` profile as documented in the knowledge indexing implementation pack. The
web service exposes no non-loopback host port and receives neither the books mount nor the extraction
workspace. Its Factory monitor receives the private runs directory as a read-only mount and exposes
only a curated latest-run projection; it does not return request files, evidence, code, or audit logs.

The bundled `n8n/knowledge-answer.workflow.json` exposes a local webhook orchestration template for
the governed answer endpoint. It is inactive by default and persists no successful execution data.
Book material remains classified `restricted` and governed `local-only`. When `verifyCurrent` is
explicitly selected, the optional cloud branch receives only the original question—no book passages,
titles, hashes, citations, local conclusions, or derived notes. Configure the provider and credential
through the private environment file. The request uses web search with response storage disabled and
returns an independent current perspective instead of silently replacing local or project evidence.
The provider route is controlled by `KNOWLEDGE_CLOUD_PROVIDERS`: `openai`, `github`, or
`openai,github`. GitHub Models is explicitly reported as a model second opinion without live search;
OpenAI remains the current-source route because its Responses API call uses web search.

## Execution Plane Gate

For the PHP Web API to ASP.NET Core pack, dispatch discovery and characterization before target
implementation. The reviewed input declares versioned legacy contract artifacts, a quarantined
database-first scaffold command, LINQPad characterization/known-bad/parity commands, and cumulative
controller/capability review groups. Execute them through `migration_factory.py run-stage`; do not
replace their receipts with model claims or hand-edited booleans. A discovery ORM snapshot remains
outside target projects, and the approved target EF model is regenerated after the design gate.

Run the worker CLI inside the isolated WSL distribution. It uses that distribution's .NET, Docker,
and repository paths:

```bash
python3 worker/factory_worker.py \
  /absolute/private/path/factory-job.yaml build \
  --playbook-root /absolute/path/to/playbook \
  --worktree /absolute/private/path/target/.worktrees/run-id \
  --receipt-directory /absolute/private/path/run/evidence/worker-receipts
```

Before execution, the worker validates local paths, reloads the named gate from the request, checks
that the target workspace is approved for isolated writes, verifies that the execution directory is
a clean Git worktree under `execution.allowedWritePaths`, and uses `subprocess` without a shell.
The receipt records the exact command, exit code, duration, request hash, and output hash.

## Codex Coding Agent

The Codex adapter executes one validated task in the approved clean worktree. It resolves the model
and reasoning effort from the current private catalog, uses `workspace-write` only for implementation
or documentation, passes the prompt through stdin, and records Codex JSONL, stderr, the final message,
token usage, and a hashed receipt. It does not commit, push, merge, deploy, or receive credentials in
the request.

Authenticate Codex on the execution host first with `codex login`. Keep cached authentication in the
host keyring or credential store, never in n8n, the request, or a mounted source workspace. For
approved API-key automation, scope `CODEX_API_KEY` to the Codex invocation rather than exporting it to
build and test processes.

```bash
python3 worker/codex_agent.py \
  /absolute/private/path/factory-job.yaml implement-site \
  --catalog /absolute/private/path/model-catalog.yaml \
  --playbook-root /absolute/path/to/playbook \
  --worktree /absolute/private/path/target/.worktrees/run-id \
  --receipt-directory /absolute/private/path/run/evidence/codex
```

Run the declared deterministic gates with `factory_worker.py` after the agent finishes. Agent success
is not gate success.

For a managed laptop without a local GPU, use the
[portable cloud profile](../portable-cloud-v1/README.md). It removes the Ollama dependency and makes
n8n optional while preserving the same request, routing, worktree, and evidence controls.

## Cloud Agent Cost Boundary

Do not place an interactive subscription token behind a generic model API. Use a supported agent CLI
or cloud-agent session under its documented authentication and billing model. For GitHub Copilot CLI,
invoke one precise bounded task per session, use explicit `--available-tools`, `--allow-tool`,
`--deny-tool`, `--add-dir`, `--no-ask-user`, and transcript controls, and never use `--allow-all` on a
non-isolated workspace. Usage-based plans charge by tokens/AI credits; legacy annual plans may still
use premium requests. Record the actual billing mode and reported cost in the run metrics.

Set `preferredModelRef` in the private request. Do not hard-code a provider's current model names or
prices in this public profile. Refresh the private catalog from the models and billing view available
to the account, give promotions explicit start/end and verification timestamps, and pass the
resolved CLI model with `--model`. A promotion changes routing only while its evidence is current.
If the model preference itself depends on that price, bind it to `preferredModelCondition`; after
the exact `endsAt` instant the router stops, excludes the preferred model, or re-optimizes according
to `onInactive`. It never repeats a date-bounded promotion on a later weekend.

Example deterministic selection:

```bash
python3 controller/model_router.py \
  --catalog /private/intake/model-catalog.yaml \
  --request /private/intake/factory-job.yaml \
  --task implement-site --role implementer \
  --capability code-generation
```

## Promotion Checklist

Do not enable unattended writes until a synthetic pilot proves all of the following:

- Invalid, over-budget, path-traversal, and blocking-decision requests are rejected.
- The worker cannot execute a caller-supplied command or write outside the approved worktree.
- A controlled known-bad result fails the differential harness.
- Local and cloud routes both persist usage and evidence without source content in n8n logs.
- Model or worker failure reaches a declared stop state without retry loops.
- No operation can merge, push, deploy, cut over traffic, mutate production data, or change a
  contract without a separate human action.
