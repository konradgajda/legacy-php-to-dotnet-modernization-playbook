# DTO Mapping Strategy

## Principles

- use explicit request and response DTOs
- avoid exposing internal domain objects directly
- implement mapping intentionally rather than relying on accidental serializer behavior
- capture legacy-compatible defaults, coercions, and null rules in one visible place

## Mapping checklist

- [ ] request binding behavior understood
- [ ] null, empty string, and missing-field behavior documented
- [ ] numeric and date conversions are explicit
- [ ] enum/string translation is defined
- [ ] response ordering or naming assumptions are preserved where required
