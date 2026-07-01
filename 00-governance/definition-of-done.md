# Definition of Done

An endpoint or migration slice is done when all of the following are true:

- legacy behavior has been documented using the repository templates
- target behavior is defined and any intentional difference is approved
- implementation is deployed behind a controlled route, toggle, or equivalent release guard
- old-vs-new comparison results are available for representative and edge-case inputs
- accepted differences are recorded explicitly
- unaccepted differences are fixed or the endpoint remains unmigrated
- logging and observability are sufficient to investigate post-release issues
- rollback or fallback steps are documented
- consumer impact has been reviewed
- relevant risks are updated in the risk register
- the decision log captures important architectural or behavioral choices

## Minimum evidence for completion

- endpoint inventory entry
- comparison test evidence or runbook reference
- risk review outcome
- migration status updated to `Migrated` or equivalent
