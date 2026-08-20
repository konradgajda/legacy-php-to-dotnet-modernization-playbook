# Canonical Response Comparison

Differential testing and production shadowing must use one versioned comparison contract. Without canonical rules, teams either report harmless differences forever or hide real regressions behind broad ignore lists.

## Comparison Contract

Define per endpoint and contract version:

| Surface | Required rules |
| --- | --- |
| Eligibility | Methods, statuses, cohorts, and requests that may be compared |
| Status | Exact match or approved mapping |
| Headers | Required, ignored, normalized, and prohibited headers |
| Media type | Type, charset, and compatibility rules |
| JSON object | Required properties, null versus missing, casing, and additional-property policy |
| Arrays | Ordered, key-sorted, or set semantics with a documented identity key |
| Values | String normalization, numeric tolerance, date/time zone, and precision |
| Dynamic data | Correlation IDs, generated IDs, timestamps, links, and environment-specific values |
| Security | Fields to redact, hash, tokenize, or never persist |
| Deviations | Approved difference IDs, scope, owner, expiry, and removal criterion |

Parse structured formats with a real parser. Do not compare JSON by sorting text or using regular expressions.

## Canonicalization Rules

Canonicalization must preserve business meaning:

- Ignore JSON object property order, but preserve array order unless the contract declares set or keyed semantics.
- Distinguish missing, `null`, empty string, zero, and empty collection unless compatibility explicitly equates them.
- Parse timestamps with offsets. Apply a tolerance only when the value is intentionally generated independently and clients do not rely on exact equality.
- Define decimal scale and rounding from the business contract; do not add a global floating-point tolerance.
- Normalize absolute links only for approved environment host differences while still comparing scheme, path, query, and identifier semantics.
- Compare error responses as carefully as successful responses, including status, error code, field path, and safe message behavior.
- Keep endpoint-specific rules narrow. A rule for one JSON path must not hide differences elsewhere.

When the same write cannot safely run twice, compare each implementation in an isolated fixture and compare resulting state, emitted messages, and external-call records rather than duplicating a live write.

## Approved Difference Registry

Every accepted difference must include:

- Stable difference ID and migration ID.
- Endpoint, status, header, or body path scope.
- Legacy and target behavior.
- Business and client impact assessment.
- Evidence and approving owner.
- Test that recognizes only the intended difference.
- Expiry or removal criterion.

An explained difference is not automatically an approved difference. Do not reduce mismatch metrics by excluding a difference before approval.

## Result Classification

Classify every eligible comparison as:

| Result | Meaning |
| --- | --- |
| Match | Canonical contracts are equivalent |
| Approved difference | A versioned registry entry matches exactly |
| Unapproved difference | Behavior differs without approval |
| Comparison error | Timeout, parse failure, truncation, unavailable target, or comparer defect |
| Ineligible | Request was excluded by a documented eligibility rule |

Report each class separately. The unapproved mismatch rate is the number of unapproved differences divided by eligible completed comparisons. Never count comparison errors or ineligible requests as matches. Publish request counts with percentages so low-volume results are visible.

## Promotion Criteria

The target profile must define per criticality:

- Minimum eligible comparisons and distinct input coverage.
- Minimum observation duration and representative traffic windows.
- Maximum unapproved differences, often zero for critical contracts.
- Maximum comparison-error rate.
- Required coverage of success, business error, framework error, authorization, boundary, and pagination cases.
- Required manual review and owner approval.

Aggregate portfolio percentages must not hide a failing low-volume endpoint. Gate each migration slice independently before using aggregate dashboards.

## Evidence Record

Store only publication-safe or organization-approved evidence:

- Comparison ID, migration ID, endpoint contract version, and comparer version.
- Request classification and non-sensitive cohort attributes.
- Legacy and target status, timing, and canonical hashes.
- Structured differences with redacted values.
- Result classification and approved difference ID where applicable.
- Timestamp, environment, and retention expiry.

Protect comparison data like production telemetry. Restrict access, encrypt it, apply retention, and prevent tokens, cookies, personal data, and secrets from entering diff stores.

## Exit Criteria

- [ ] One versioned comparer is used by tests, LINQPad validation, and shadow telemetry.
- [ ] Every endpoint has explicit eligibility and canonicalization rules.
- [ ] Approved differences have owners, tests, and removal criteria.
- [ ] Metrics expose sample count, comparison errors, and each result class.
- [ ] Promotion criteria are approved before evidence is collected.
- [ ] Sensitive values are redacted before storage.
