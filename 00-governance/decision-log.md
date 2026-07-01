# Decision Log

Record material migration decisions as ADR-style entries.

## Entry Template

| Field | Description |
|---|---|
| ID | Unique identifier such as `ADR-001` |
| Date | Decision date in `YYYY-MM-DD` format |
| Status | Proposed, Accepted, Superseded, or Rejected |
| Context | What problem or constraint exists |
| Decision | What was chosen |
| Consequences | Expected benefits, costs, and trade-offs |
| Alternatives considered | Other options that were evaluated |

## Example Entries

### ADR-001
- **ID:** ADR-001
- **Date:** 2026-07-01
- **Status:** Accepted
- **Context:** The migration needs to reduce regression risk while moving from legacy PHP to ASP.NET Core.
- **Decision:** Use a compatibility-first delivery strategy with direct old-vs-new API comparison before cutover.
- **Consequences:** Delivery may feel slower initially, but risk becomes measurable and behavior drift is easier to detect.
- **Alternatives considered:** Big-bang rewrite, contract redesign before parity, manual-only QA.

### ADR-002
- **ID:** ADR-002
- **Date:** 2026-07-01
- **Status:** Accepted
- **Context:** This repository may later inform sanitized public writing.
- **Decision:** Store only generalized, placeholder-based content with no client identifiers or proprietary code.
- **Consequences:** Notes are safer to reuse, but details must be abstracted carefully during discovery.
- **Alternatives considered:** Mixed sanitized and non-sanitized notes, private raw-note repository.
