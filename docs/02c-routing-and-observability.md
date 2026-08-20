# Production Routing and Observability

The routing layer is the migration control plane. Route matching, health, failback, identity propagation, and telemetry are separate concerns and must be specified explicitly.

## Routing Contract

For every migrated route, record:

| Area | Required decision |
| --- | --- |
| Match | Host, path, method, headers, query semantics, priority, and trailing-slash behavior |
| Assignment | Shadow eligibility, canary cohort key, percentage, and stickiness |
| Destination | Address, TLS validation, health checks, load balancing, and capacity |
| Forwarding | Original host, scheme, client IP, correlation ID, trace context, and required application headers |
| Limits | Request body, response body, header, connection, and streaming limits |
| Timeouts | Connect, request, idle, and shadow-comparison budgets |
| Failure | Failback, error response, circuit behavior, and operator override |
| Security | Trusted proxy boundaries, header sanitization, authentication placement, and administration access |

A catch-all route handles requests that do not match a more specific route. It does not provide health-based failover for requests that already matched an unhealthy target route.

## Forwarded Headers and Trust

Configure both applications to trust forwarded headers only from known proxies. Strip untrusted client-supplied forwarding and correlation headers at the edge, then set canonical values. Verify URL generation, HTTPS redirects, secure cookies, client-IP logging, and authorization policies behind the proxy.

Propagate W3C trace context where supported. Use one comparison or migration ID to connect gateway routing, legacy execution, target execution, response comparison, and write-audit evidence. Never place tokens or sensitive payload fields in tags, metric dimensions, or log messages.

## Timeouts, Retries, and Failback

- Set target and shadow time budgets below the client-facing request budget.
- Do not retry unsafe methods unless an idempotency contract makes duplicate execution harmless.
- Keep retries bounded and include them in capacity calculations.
- Distinguish destination health from application correctness; a healthy process can still return invalid results.
- Make failback explicit, auditable, and tested. Automatic failback is appropriate only when the legacy destination can safely accept the traffic and data ownership has not moved irreversibly.
- Define behavior when route configuration or feature-flag services are unavailable. During coexistence, defaulting to the proven legacy route is usually safest.

## Shadow and Canary Rules

- Shadow only side-effect-free reads by default and return the legacy response.
- Isolate target timeouts and failures from the authoritative legacy request.
- Use stable canary assignment, such as a hashed account or tenant identifier, when workflows require consistency across requests.
- Exclude operators, synthetic probes, or high-risk tenants only through documented rules; silent sampling bias invalidates evidence.
- Record actual traffic counts per route and cohort, not only configured percentages.
- Keep one authoritative writer for each request.

## Required Telemetry

At minimum, capture by migration ID, route, destination, and cohort:

- Request count, status classes, application error codes, and authorization outcomes.
- P50, P95, and P99 latency plus timeout and cancellation counts.
- Active connections, saturation, queue depth, and destination health.
- Shadow comparison outcomes and reasons for unapproved differences.
- Retry, circuit, failback, and configuration-change events.
- Database and integration dependency latency and failures.

Control metric cardinality: do not use raw user IDs, URLs with identifiers, error messages, or correlation IDs as metric labels. Keep high-cardinality detail in protected traces or logs.

## Operational Validation

Before production traffic:

1. Test route precedence and unmatched paths.
2. Verify forwarded identity, scheme, host, client IP, and trace context.
3. Exercise destination timeout, unhealthy target, configuration outage, and legacy failback scenarios.
4. Confirm write requests are never duplicated by shadow behavior.
5. Load-test dual-system capacity, gateway connections, and database connection pools.
6. Rehearse the operator override and verify its audit trail and propagation time.
7. Confirm dashboards and alerts use the approved SLOs and rollback thresholds.

## Exit Criteria

- [ ] Route, assignment, forwarding, timeout, health, and failure contracts are approved.
- [ ] Canary cohort behavior is stable and measurable.
- [ ] Correlation works across gateway, PHP, .NET, dependencies, and comparison evidence.
- [ ] Capacity includes shadow and failback load.
- [ ] Operator rollback is access-controlled, audited, and rehearsed.