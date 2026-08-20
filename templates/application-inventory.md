# Application Migration Inventory

- Migration ID:
- Application name (neutral/public alias if needed):
- Business owner:
- Technical owner:
- Data classification:
- Criticality: Low / Medium / High
- Migration status: Candidate / Discovery / Planned / In progress / Cut over / Decommissioned

## Runtime

| Field | Value |
| --- | --- |
| Language/runtime | |
| Framework/version | |
| Hosting model | |
| Deployment frequency | |
| Support status | |

## Interfaces

| Direction | System role | Protocol | Authentication | Criticality | Notes |
| --- | --- | --- | --- | --- | --- |
| Inbound | | | | | |
| Outbound | | | | | |

## Data Stores

| Store role | Technology | Access | Data classification | Size/growth | Backup/restore verified |
| --- | --- | --- | --- | --- | --- |
| | | Read / Write | | | |

## Application Surface

| Surface | Count | Evidence source | Unknowns |
| --- | ---: | --- | --- |
| HTTP endpoints | | | |
| Scheduled jobs | | | |
| Queue consumers/producers | | | |
| User interfaces | | | |
| File operations | | | |
| External integrations | | | |

## Quality Baseline

| Measure | Current value | Evidence |
| --- | --- | --- |
| Automated tests | | |
| Coverage | | |
| Known defects | | |
| p50/p95 latency | | |
| Peak throughput | | |
| Error rate | | |

## Risks

| Risk | Likelihood | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- |
| | Low / Medium / High | Low / Medium / High | | |

## Fit-Gap Summary

| Area | Classification | Rationale |
| --- | --- | --- |
| Runtime | Direct / Adapt / Redesign | |
| HTTP contract | Direct / Adapt / Redesign | |
| Data access | Direct / Adapt / Redesign | |
| Authentication | Direct / Adapt / Redesign | |
| Deployment | Direct / Adapt / Redesign | |

## Exit Criteria

- [ ] Ownership confirmed.
- [ ] Data classification approved.
- [ ] Interfaces and callers inventoried.
- [ ] Runtime and dependency versions verified.
- [ ] Migration and rollback strategies selected.
- [ ] Unknowns have owners and due dates.
