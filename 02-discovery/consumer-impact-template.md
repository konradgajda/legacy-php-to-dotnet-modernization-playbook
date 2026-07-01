# Consumer Impact Template

## Consumer Summary

- **Consumer ID:** CON-001
- **Consumer name:** ExampleConsumer
- **Consumer type:** Internal app / external client / batch / integration
- **Endpoints used:**
- **Authentication expectations:**
- **Versioning expectations:**
- **Known parsing sensitivities:**
- **Known retry behavior:**
- **Tolerance for field additions:**
- **Tolerance for field removals or renames:**

## Impact analysis

| Potential change | Consumer impact | Detection method | Mitigation | Owner |
|---|---|---|---|---|
| Response field casing change | High | Comparison tests / consumer coordination | Preserve contract | |
| Status code change | High | Replay / monitoring | Keep legacy semantics | |
| Timing / timeout change | Medium | Performance tests / logs | Gradual rollout | |

## Notes

Document undocumented consumers as risks, not assumptions.
