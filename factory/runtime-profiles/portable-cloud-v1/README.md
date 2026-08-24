# Portable Cloud Factory Runtime v1

Use this assisted profile for the rare case where the playbook is carried on removable media to a
managed work laptop without a suitable GPU. It deliberately has no Ollama, CUDA, or local-model
dependency. Codex performs bounded cloud-agent work and local deterministic tools provide the gates.

Confirm that company policy permits removable media, cloud model use, and transfer of the selected
source classification before copying or running anything. Do not use this profile to bypass endpoint,
network, repository, or data-loss-prevention controls.

## Laptop-local prerequisites

- Git, Python 3, the workload SDKs, and Codex CLI are installed on the laptop.
- `codex login status` succeeds. Credentials may use the protected D: drive described below. For
  approved automation, expose `CODEX_API_KEY` only to the single Codex invocation.
- `gh auth status` succeeds or Git uses an approved SSH agent/credential manager when GitHub access
  is required.
- The private request, current model catalog, worktree, evidence, and credential store may live on
  the protected D: drive.

Keep credential files in a dedicated private directory outside the public playbook tree, for example
`D:\FactoryPrivate\credentials`. Restrict that directory to the current user. Never place credential
values in Factory requests, model catalogs, n8n workflows, Git history, transcripts, or receipts.
When D: is mounted in WSL, use its `/mnt/d/...` path only as a credential-store location; do not pass
credential values as command arguments.

## Prepare the run

Copy `model-catalog.example.yaml` into the laptop-private intake directory. Replace the placeholder
model slugs and synthetic timestamps with model availability observed for the signed-in account.
Set a short `validUntil`. Create or update a validated Factory request whose allowed model references
are `codex-code-model` and `codex-reasoning-model`, and whose paths point to laptop-local directories.

Validate before invoking the agent:

```bash
python3 /path/to/playbook/scripts/validate_factory_job.py \
  /private/intake/factory-job.yaml --check-paths

codex login status
git -C /private/worktrees/job status --short
```

Run one bounded task:

```bash
python3 /path/to/playbook/factory/runtime-profiles/hybrid-wsl-v1/worker/codex_agent.py \
  /private/intake/factory-job.yaml implement-site \
  --catalog /private/intake/model-catalog.yaml \
  --playbook-root /path/to/playbook \
  --worktree /private/worktrees/job \
  --receipt-directory /private/evidence/codex
```

Then run every required deterministic gate with `factory_worker.py`. Review the diff and receipts
before a separate human-controlled commit, push, draft pull request, merge, or deployment action.
n8n is optional in this mode; direct CLI execution avoids carrying the Docker control plane for a
rare laptop job.
