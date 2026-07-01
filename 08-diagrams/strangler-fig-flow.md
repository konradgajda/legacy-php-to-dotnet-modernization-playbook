# Strangler Fig Flow

```mermaid
flowchart TD
    A[Consumer request] --> B{Gateway or routing layer}
    B -->|Unmigrated route| C[LegacyApi]
    B -->|Migrated route| D[TargetApi]
    C --> E[Legacy dependencies]
    D --> F[Modernized dependencies]
    D --> G[Comparison and monitoring evidence]
```
