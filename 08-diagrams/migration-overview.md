# Migration Overview Diagram

```mermaid
flowchart TD
    A[Discover legacy behavior] --> B[Document endpoints and dependencies]
    B --> C[Assess risks and unknowns]
    C --> D[Design ASP.NET Core replacement]
    D --> E[Implement migration slice]
    E --> F[Run old-vs-new comparison]
    F --> G{Differences acceptable?}
    G -- No --> H[Fix drift or revise design]
    H --> F
    G -- Yes --> I[Deploy behind controlled route or flag]
    I --> J[Monitor and validate]
    J --> K[Mark migrated]
```
