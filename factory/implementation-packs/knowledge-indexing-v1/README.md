# Knowledge Indexing v1

Local-first, incremental PDF indexing for the Migration Factory. The pack discovers immutable source
revisions, extracts page/section/paragraph-aware chunks, classifies documents that require OCR,
generates embeddings with a local model, and writes continuously refreshed progress reports.

Book files, extracted text, embeddings, and completed manifests remain in the authorized private
workspace. The public pack contains only synthetic configuration and deterministic controls.

## Commands

```bash
python3 -m venv /private/knowledge/.venv
/private/knowledge/.venv/bin/pip install -r requirements.txt
/private/knowledge/.venv/bin/python scripts/knowledge_factory.py run /private/knowledge/request.yaml
/private/knowledge/.venv/bin/python scripts/knowledge_factory.py status /private/knowledge/request.yaml
```

`run` is resumable. Existing source hashes and completed stages are reused. Changed files create new
source revisions; they are never silently merged with old chunks.

## Progress

The workspace receives:

- `progress.json`: machine-readable stage and counters.
- `progress.md`: concise human report.
- `status.html`: auto-refreshing dashboard suitable for a local HTTP server.
- `inventory.json`: source hashes, metadata, page counts, stage state, and errors.
- `sources/<source-id>/source.yaml`: provenance and rights manifest.
- `sources/<source-id>/chunks.jsonl`: extracted chunks with exact locators.
- `sources/<source-id>/repository-references.jsonl`: GitHub, GitLab, and Bitbucket URLs with the
  source locator and a default `pending` / `none` retrieval decision.
- `sources/<source-id>/embeddings.npz`: local model vectors tied to chunk IDs.

Overall progress weights each book as 5% discovery, 45% extraction, 40% embedding, and 10% final
index readiness. A book classified `needs-ocr` stops before embedding and remains visible as blocked,
preventing an incomplete extraction from looking complete.

## Quality Boundary

- Source files are mounted/read as read-only input.
- No book content is sent to a cloud model.
- Unknown rights prohibit extraction-derived notes, quotation, and embeddings.
- Printed page labels are never inferred from PDF offsets. Missing labels remain `unresolved`.
- OCR is a separate reviewed stage because it changes text quality and page reconstruction.
- Retrieval evaluation and database promotion follow only after extraction and embedding quality
  evidence is available.
- Referenced repositories are never cloned automatically. Clone access requires explicit approval,
  a reviewed license, and an immutable pinned revision.

## n8n Orchestration

Import `factory/runtime-profiles/hybrid-wsl-v1/n8n/knowledge-indexing.workflow.json`, create an HTTP
Header Auth credential containing `Authorization: Bearer <KNOWLEDGE_WORKER_TOKEN>`, and assign it to
both HTTP Request nodes. Start the isolated worker and n8n queue processes with:

```bash
docker compose --profile knowledge-index up -d knowledge-worker n8n-main n8n-worker
```

The worker alone mounts the book directory. The workflow starts or resumes the approved
`knowledge-indexing.yaml`, polls aggregate progress, and stores no extracted text in n8n execution
data. Keep the imported workflow inactive until the request paths, rights, retention, and credential
have been reviewed.

The base profile runs on CPU. After NVIDIA Container Toolkit is installed and `docker run --gpus
all ... nvidia-smi` succeeds, add the GPU overlay:

```bash
docker compose -f compose.yaml -f compose.knowledge-gpu.yaml \
  --profile knowledge-index up -d knowledge-worker n8n-main n8n-worker
```

## Governed Hybrid Retrieval

Completed artifacts can be promoted without extracting or embedding the books again. The retrieval
schema keeps chunk sets and embedding model revisions separate, so a future chunking strategy or
model creates a parallel candidate rather than replacing the current evidence.

Set the database connection in the environment rather than placing its password in shell history.
For an existing PostgreSQL volume, apply the additive migration explicitly and import the private
workspace using the immutable model revision that produced the vectors:

```bash
export KNOWLEDGE_DATABASE_URL='postgresql://migration_factory:<password>@127.0.0.1:5432/migration_factory'
REVISION=5617a9f61b028005a4858fdac845db406aefb181
python3 scripts/knowledge_retrieval.py verify /private/knowledge
python3 scripts/knowledge_retrieval.py initialize
python3 scripts/knowledge_retrieval.py import /private/knowledge --model-revision "$REVISION"
```

The import is idempotent and verifies source, chunk, vector count/order, dimensions, text hashes, and
embedding artifact hashes. Imported chunk sets remain `candidate`. Create a private evaluation corpus
from `templates/retrieval-evaluation.example.json`; include representative exact, conceptual,
cross-source, stale-source, and misleading-neighbor cases. Run the quality gate:

```bash
python3 scripts/knowledge_retrieval.py evaluate /private/knowledge/retrieval-evaluation.json \
  --model-revision "$REVISION" --minimum-recall 0.80 --minimum-mrr 0.60
python3 scripts/knowledge_retrieval.py promote --model-revision "$REVISION"
```

Promotion refuses to activate candidates without a persisted passing evaluation. Once active, query
the hybrid index:

```bash
python3 scripts/knowledge_retrieval.py search \
  'How should observable API error behavior be preserved during migration?' \
  --model-revision "$REVISION" --classification-ceiling internal
```

In the WSL runtime, agents should use the isolated Compose CLI so neither the database password nor
private paths appear in their command arguments:

```bash
docker compose --env-file /mnt/d/secrets/migration-factory.env \
  -f factory/runtime-profiles/hybrid-wsl-v1/compose.yaml \
  -f factory/runtime-profiles/hybrid-wsl-v1/compose.knowledge-gpu.yaml \
  run --rm knowledge-query search '<bounded engineering question>' \
  --model-revision 5617a9f61b028005a4858fdac845db406aefb181 \
  --classification-ceiling restricted
```

Search combines language-neutral PostgreSQL full-text ranking and cosine vector ranking with
Reciprocal Rank Fusion. It records the query hash, model, policy ceiling, ranks, and selected chunks;
raw query text is not retained unless `--store-query` is explicitly supplied. Results are labelled
as untrusted retrieved text. Version-sensitive, security-sensitive, and regulatory sources are
excluded when their refresh evidence is missing or stale. Retrieved guidance remains advisory and
requires current primary-source verification for time-sensitive claims.

## Local Web Interface

Start the browser interface with the private environment file and GPU overlay:

```bash
docker compose --env-file /mnt/d/secrets/migration-factory.env \
  -f factory/runtime-profiles/hybrid-wsl-v1/compose.yaml \
  -f factory/runtime-profiles/hybrid-wsl-v1/compose.knowledge-gpu.yaml \
  --profile knowledge-retrieval up -d postgres knowledge-web
```

Open `http://127.0.0.1:8770`. In this WSL profile the service uses host networking so it can reach
the existing host-only Ollama endpoint; both the web server and password-protected PostgreSQL port
remain bound only to loopback. The service uses a fixed `restricted`
classification ceiling for the owner-authorized local library, keeps the embedding model loaded
between searches, and stores no raw query text in the retrieval audit. The container mounts the model
cache but not the books or extraction workspace. Browser responses use no-store caching, a restrictive
Content Security Policy, local-origin checks, bounded request and result sizes, and escaped DOM text.

The **Factory monitor** tab reads only `state.json` files from the private Factory runs mount. It
selects the most recently updated run, refreshes every five seconds, and shows aggregate progress,
the running or last terminal task, route, attempts, token/cost counters, and the filtered task queue.
The API deliberately omits evidence references, result reasons, request content, source code, model
prompts, and audit-log details. An active run with no update for two minutes is marked `STALE`.

The default **Ask the library** mode retrieves up to ten local passages, sends only that bounded
context to the local Ollama model, and validates its JSON and citation IDs before returning an
answer. The response separates durable directions, hypotheses, claims pending current verification,
project checks, limitations, and exact local source locators. It cannot mark version-, security-, or
normative claims as verified. The source processing policy is `local-only`, so neither passages nor
derived notes are eligible for cloud processing.

Optional current verification is selected explicitly per question. Set
`KNOWLEDGE_CLOUD_VERIFY_ENABLED=true` and provide `OPENAI_API_KEY` only through the private environment
file. The Responses API request uses web search and `store: false`; it contains only the original
question. Passages, titles, hashes, citations, local conclusions, and derived notes are excluded. The
result is displayed as an independent current perspective and does not silently override project
evidence or the local advisory answer.

Set `KNOWLEDGE_CLOUD_PROVIDERS` to `openai`, `github`, or `openai,github`. OpenAI uses web search and
can return source links. GitHub Models uses its inference endpoint as an independent second opinion;
because that endpoint has no built-in live web-search tool, the service labels it
`second-opinion-no-live-search` rather than current verification. GitHub requires a fine-grained
`GITHUB_MODELS_TOKEN` with `models: read` permission.

An optional n8n workflow is available at `n8n/knowledge-answer.workflow.json`. Its webhook forwards
the explicit `verifyCurrent` choice to the internal `knowledge-web` service and returns the governed
answer. Importing the workflow does not activate it. The cloud branch may receive the independently
approved original question, never book passages or derived local notes.

Stop the interface without deleting PostgreSQL data:

```bash
docker compose --env-file /mnt/d/secrets/migration-factory.env \
  -f factory/runtime-profiles/hybrid-wsl-v1/compose.yaml \
  -f factory/runtime-profiles/hybrid-wsl-v1/compose.knowledge-gpu.yaml \
  --profile knowledge-retrieval stop knowledge-web
```
