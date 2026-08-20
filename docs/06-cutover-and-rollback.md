# Phase 6: Cutover & Rollback

## Principle

Every migration step must be **reversible**. If something goes wrong, traffic routes back to PHP within minutes, not hours.

## Cutover Timeline

```mermaid
gantt
    title Endpoint Cutover Timeline (Medium Criticality)
    dateFormat  YYYY-MM-DD
    section Preparation
        Contract tests passing       :done, prep1, 2026-01-01, 3d
        Load test baseline          :done, prep2, after prep1, 2d
    section Shadow Mode
        Deploy .NET (shadow)        :active, shadow1, after prep2, 1d
        Monitor response comparison :shadow2, after shadow1, 6d
    section Canary
        10% traffic to .NET         :canary1, after shadow2, 3d
        50% traffic to .NET         :canary2, after canary1, 4d
    section Full Cutover
        100% traffic to .NET        :crit, full1, after canary2, 1d
        Soak period                 :full2, after full1, 14d
    section Decommission
        Remove PHP endpoint         :decomm, after full2, 1d
```

## Rollback Decision Tree

```mermaid
flowchart TD
    A[🚨 Issue Detected] --> B{Immediate rollback threshold exceeded?}

    B -->|Yes| C[🔴 Immediate Rollback]
    B -->|No| D{Latency SLO breached?}

    D -->|Yes| C
    D -->|No| E{Data integrity violation?}

    E -->|Yes| F[🔴 Rollback + Data Recovery]
    E -->|No| G{Warning threshold exceeded?}

    G -->|Yes| H[🟡 Investigate - 30 min window]
    G -->|No| I[🟢 Monitor - likely transient]

    H -->|Not resolved| C
    H -->|Resolved| I

    C --> J[Route ALL traffic → PHP]
    F --> J
    J --> K[Notify stakeholders]
    K --> L[Post-mortem & fix]
    L --> M[Re-attempt cutover]

```

## Cutover Process

### 6.1 Pre-Cutover Checklist

- [ ] All validation gates passed (see Phase 5)
- [ ] Rollback procedure documented and tested
- [ ] On-call team briefed and available
- [ ] Monitoring dashboards ready
- [ ] Communication sent to stakeholders
- [ ] Feature flags configured (if using)

### 6.2 Cutover Stages

The following is an example schedule. Use traffic volume, criticality, business calendar, and the minimum evidence defined by the target profile to set actual stage durations.

```
Day 0:  Shadow mode enabled (both receive traffic, compare responses)
Day 7:  Canary 10% (small traffic slice to .NET)
Day 10: Canary 50%
Day 14: Full cutover (100% to .NET)
Day 28: Soak period ends → decommission PHP endpoint
```

Adjust timeline based on endpoint criticality:

| Criticality | Shadow | Canary | Soak |
|-------------|--------|--------|------|
| Low | 3 days | 3 days | 1 week |
| Medium | 1 week | 1 week | 2 weeks |
| High | 2 weeks | 2 weeks | 4 weeks |

### 6.3 Feature Flags

Use a feature flag or equivalent routing configuration for rollback without deployment. Apply it at the gateway or routing control plane rather than scattering routing decisions through application business code. Define one source of truth, propagation time, audit history, access control, and fail-safe behavior if the configuration service is unavailable. During coexistence, the safe default is normally the proven PHP route.

See [Production Routing and Observability](02c-routing-and-observability.md).

## Rollback Procedures

### Instant Rollback (< 5 minutes)

**Trigger**: Error rate spike, P95 latency > threshold, data corruption detected.

**Action**: Flip the routing layer back to PHP.

```bash
# YARP: Update config to remove .NET route
# NGINX: Comment out proxy_pass to dotnet, reload
sudo nginx -s reload

# Feature flag: Disable the .NET flag
# Azure API Management: Switch backend in policy
```

### Data Rollback

If the .NET endpoint wrote corrupt data:

1. Stop traffic to .NET immediately
2. Identify affected records (use audit logs / timestamps)
3. Restore from point-in-time backup or apply corrective scripts
4. Verify data integrity before re-enabling

The endpoint specification must identify writes by migration ID or another auditable marker before cutover. Follow [Incident and Data Recovery](06a-incident-and-data-recovery.md) for containment, reconciliation, corrective scripts, and recovery verification.

### Full Application Rollback

If the entire .NET service is unstable:

1. Route ALL traffic back to PHP via routing layer
2. Disable .NET service
3. Investigate root cause
4. Fix, retest, and re-attempt cutover

## Monitoring During Cutover

### Key Metrics to Watch

The following values are illustrative starting points. Replace them with endpoint-specific SLOs and rollback thresholds approved before canary traffic begins.

| Metric | Alert Threshold | Action |
|--------|----------------|--------|
| Error rate (5xx) | > 1% | Investigate; rollback if > 5% |
| P95 latency | > 2x baseline | Investigate |
| P99 latency | > 3x baseline | Rollback |
| Response mismatch | > 0.5% | Investigate |
| CPU/Memory | > 80% sustained | Scale or rollback |
| Active connections | Dropping | Investigate connectivity |

### Dashboards

Create a migration-specific dashboard showing:
- Side-by-side latency (PHP vs .NET)
- Error rates by endpoint
- Traffic split percentages
- Response comparison results

## Communication Plan

| When | Who | What |
|------|-----|------|
| Pre-cutover (1 week) | Stakeholders | Migration schedule, expected impact |
| Cutover day | Engineering team | Real-time status in Slack/Teams |
| Post-cutover (24h) | Stakeholders | Success confirmation or rollback notice |
| Post-soak | All | Decommission announcement |

## Deliverables

- [ ] Cutover runbook per endpoint
- [ ] Rollback tested in staging
- [ ] Monitoring dashboards configured
- [ ] On-call rotation for cutover periods
- [ ] Post-cutover review template
