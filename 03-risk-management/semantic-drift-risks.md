# Semantic Drift Risks

Semantic drift happens when the new implementation is technically correct by new standards but no longer behaves like the legacy contract.

## Common drift patterns

- replacing permissive parsing with strict parsing without approval
- converting nulls to empty collections or vice versa
- normalizing casing, ordering, or date formats unintentionally
- changing default values because DTOs or serializers behave differently
- swapping custom error payloads for framework-default responses
- making writes more transactional or less transactional than before

## Review questions

- Is this behavior observed in the legacy system or assumed?
- If behavior is surprising, is it still part of the contract?
- Has the difference been documented as accepted or as a defect?
- Would a consumer notice the change without reading the source code?
