# Data Flow Template

## Flow Summary

- **Flow ID:** FLOW-001
- **Trigger:**
- **Entry point:** `ExampleEndpoint`
- **Primary data sources:**
- **Primary side effects:**
- **Consumers of outputs:**

## Step-by-step flow

| Step | Component | Input | Transformation / rule | Output | Failure mode |
|---|---|---|---|---|---|
| 1 | LegacyApi | Request | Validate input | Normalized request | 400-style error |
| 2 | ExampleService | Parameters | Query data | Record set | Timeout / empty result |
| 3 | LegacyApi | Record set | Shape response | JSON payload | Serialization difference |

## Notes

- identify hidden business rules
- note ordering or formatting dependencies
- capture where null, missing, and default values are introduced
