# Application Migration Inventory

- Migration ID:
- Application name (neutral/public alias if needed):
- Business owner:
- Technical owner:
- Data classification:
- Criticality: Low / Medium / High
- Migration status: Candidate / Discovery / Planned / In progress / Cut over / Decommissioned
- Migration kernel/version:
- Source profile/version:
- Target profile/version:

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

## Coexistence Contracts

| Contract | Selected approach | Owner | Evidence/decision | Open risk |
| --- | --- | --- | --- | --- |
| Authentication and authorization | | | | |
| Data and schema | | | | |
| Routing, failback, and observability | | | | |
| Canonical response comparison | | | | |
| Non-HTTP workload ownership | | | | |
| Incident and data recovery | | | | |

## Traceability

- Migration traceability matrix:
- Intermediate migration model/version:
- Architecture validation command:
- Contract/parity validation command:
- Customer evidence repository or system of record:

## Exit Criteria

- [ ] Ownership confirmed.
- [ ] Data classification approved.
- [ ] Interfaces and callers inventoried.
- [ ] Runtime and dependency versions verified.
- [ ] Identity, data, routing, and non-HTTP ownership contracts selected.
- [ ] Baselines include representative traffic periods and sample counts.
- [ ] Migration and rollback strategies selected.
- [ ] Data and side-effect recovery are feasible and owned.
- [ ] Target profile and validation commands are recorded.
- [ ] Unknowns have owners and due dates.
