# Endpoint Specification: <METHOD path>

## Source

- Legacy route/controller/action: TODO_REQUIRED
- Swagger/OpenAPI/controller-derived artifact IDs and revisions: TODO_REQUIRED
- Documentation/source/runtime differences and classification: TODO_REQUIRED or `None`
- Authentication and middleware: TODO_REQUIRED
- Dependencies and side effects: TODO_REQUIRED
- Evidence revision: TODO_REQUIRED

## Request Contract

- Method/path/query/headers: TODO_REQUIRED
- Accepted content types: TODO_REQUIRED
- Route and body binding behavior: TODO_REQUIRED
- Validation and normalization: TODO_REQUIRED
- Casing, null, empty, omitted, and duplicate-key behavior: TODO_REQUIRED

## Response Contract

| Scenario | Status | Headers | Body shape | Side effects | Evidence/test |
| --- | --- | --- | --- | --- | --- |

## Compatibility Decisions

- Ordering or byte-level requirements: TODO_REQUIRED
- Timestamp/date/number behavior: TODO_REQUIRED
- Error envelope behavior: TODO_REQUIRED
- Known quirks and preserve/change decisions: TODO_REQUIRED

## Target Mapping

- Request DTO and mapping: TODO_REQUIRED
- Application input/result outcomes: TODO_REQUIRED
- Domain rules: TODO_REQUIRED or `None`
- Repository/integration operations: TODO_REQUIRED
- Response DTO and HTTP mapping: TODO_REQUIRED

## Verification

- Happy, edge, validation, auth, not-found, conflict, and dependency-failure cases: TODO_REQUIRED
- Controlled known-bad case: TODO_REQUIRED
- Differential result: TODO_REQUIRED
- Documentation-diff candidates classified by runtime evidence: TODO_REQUIRED or `None`
- Generated OpenAPI paths, parameters, request bodies, media types, responses, schemas, and nullability: TODO_REQUIRED
- Repeated record-level performance probe and correlated diagnostic evidence: TODO_REQUIRED or `None`
- Approved deviations: TODO_REQUIRED or `None`
