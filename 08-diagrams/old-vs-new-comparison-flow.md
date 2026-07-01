# Old vs New Comparison Flow

```mermaid
flowchart LR
    A[Test case] --> B[Build equivalent requests]
    B --> C[Call LegacyApi]
    B --> D[Call TargetApi]
    C --> E[Capture legacy response]
    D --> F[Capture target response]
    E --> G[Normalize dynamic fields]
    F --> G
    G --> H[Compare status headers and body]
    H --> I{Difference found?}
    I -- No --> J[Mark compatible]
    I -- Yes --> K[Classify accepted difference or defect]
```
