# Migration Slice Checklist

- Migration ID:
- Pull request:
- Owner:
- Reviewer:

## Discovery

- [ ] Legacy route and implementation references are recorded.
- [ ] Callers and input sources are known.
- [ ] Database, filesystem, queue, and external side effects are known.
- [ ] Success, business-error, and framework-error behavior is captured.
- [ ] Data classification is recorded; fixtures are synthetic or approved.

## Design

- [ ] Fit-gap classification is approved.
- [ ] Target layers and dependencies follow the target profile.
- [ ] Compatibility behavior is isolated.
- [ ] Deliberate deviations have decision records and owners.
- [ ] Transaction, concurrency, and idempotency behavior is explicit.
- [ ] Rollback remains technically possible.

## Implementation

- [ ] HTTP adapters contain no business or persistence logic.
- [ ] I/O is asynchronous and cancellation-aware.
- [ ] SQL is parameterized.
- [ ] Secrets and personal data are not logged.
- [ ] Public contracts use explicit request, response, and error types.
- [ ] Generated code is identified and reviewed according to policy.

## Verification

- [ ] Unit tests cover rules and helpers.
- [ ] Integration tests cover persistence and adapters.
- [ ] Contract tests cover status, shape, casing, and serialization.
- [ ] Differential tests compare old and new behavior over a sanitized corpus.
- [ ] Write tests verify persisted state and restore fixtures.
- [ ] Unexplained mismatches equal zero.
- [ ] Performance is measured against an agreed baseline.

## Operations

- [ ] Configuration and secrets are externalized.
- [ ] Health probes reflect dependency semantics.
- [ ] Structured logs include correlation identifiers.
- [ ] Metrics, traces, alerts, and dashboards are ready.
- [ ] Capacity, timeout, retry, and rate-limit behavior is tested.
- [ ] Deployment and rollback procedures are exercised.

## Publication Safety

- [ ] No internal URLs, hostnames, resource names, accounts, or project codes.
- [ ] No customer documents, proprietary code, screenshots, or real data.
- [ ] No credentials, tokens, certificates, or connection strings.
- [ ] Staged changes pass secret and organization-name scans.
- [ ] Every included artifact has publication permission and compatible licensing.

## Approval

- [ ] Engineering review complete.
- [ ] Security review complete where required.
- [ ] Application owner accepts behavior.
- [ ] Operations accepts deployment and support.
- [ ] Cutover and rollback owners are named.
