# Factory Job Request Form

Use this technology- and workload-neutral envelope when the same controlled runtime will perform a
migration, build a new website, produce documentation, or execute another governed delivery job.
The selected implementation pack supplies the workload-specific method and gates; the runtime does
not reuse migration assumptions for a greenfield website.

Keep completed forms, pricing catalogs, materials, templates, credentials, and outputs in the
authorized private execution workspace. This public repository contains only the empty form and
synthetic examples.

## Required owner input

1. Identify the job type, implementation-pack version, objective, deliverables, and falsifiable
   success criteria.
2. Declare read-only source and template workspaces separately from the isolated-write target.
3. Inventory every material with precedence, classification, cloud policy, and evidence that its
   use is authorized.
4. Set autonomy, time/retry/cloud budgets, command prefixes, write paths, prohibited actions, and
   stop conditions.
5. Set `preferredModelRef`, selection mode, allowed fallbacks, requested reasoning effort, maximum
   normalized cost, catalog freshness, and promotion handling. Task overrides may pin or prefer
   another model and reasoning effort for a specific role. When a preference is economical only
   during one promotion, add
   `preferredModelCondition.promotionRef` and choose `stop`, `fallback`, or `reoptimize` for the
   instant that promotion becomes inactive. Keep local models support-only unless representative
   evaluations prove they satisfy the same implementation and review gates as the cloud coding route.
6. Record deterministic gates and demonstrate that the gate harness detects a controlled known-bad
   result before permitting unattended writes.
7. Keep merge, deployment, external publication, production mutation, contract changes, and
   destructive operations human-controlled.

## Model selection modes

| Mode | Behavior |
| --- | --- |
| `pinned` | Use the preferred model or stop. |
| `preferred-first` | Use the preferred capable model; use an allowed fallback only when required. |
| `cost-optimized` | Select the cheapest capable allowed model using verified current pricing. |
| `quality-first` | Select the highest quality tier within the task cost ceiling. |

Promotions must have a source, verification timestamp, explicit start and end, and an effective-cost
multiplier. An expired or stale catalog follows `pricingFallback`; `stop` is recommended for
unattended runs. Promotion intervals are not recurring: the end is exclusive, and every task is
routed using the time at which that task is dispatched.

## Validation

```bash
python3 scripts/validate_factory_job.py /private/path/factory-job.yaml
```

Use `--check-paths` on the execution host after copying the request and model catalog into the same
private intake directory.
