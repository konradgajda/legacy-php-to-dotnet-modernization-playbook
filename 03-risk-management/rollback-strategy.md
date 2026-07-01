# Rollback Strategy

## Principles

- rollback planning is part of design, not an afterthought
- every endpoint rollout should have a clearly defined fallback path
- rollback must preserve consumer continuity, not just deployment health

## Rollback options

- route traffic back to `LegacyApi`
- disable a feature flag or endpoint switch
- revert a proxy or gateway mapping
- disable a side-effecting path while continuing read-only behavior
- pause rollout to a limited consumer group

## Minimum rollback checklist

- [ ] rollback trigger conditions are defined
- [ ] rollback mechanism is tested or rehearsed
- [ ] monitoring signals for rollback are agreed
- [ ] owner and communication path are known
- [ ] data correction steps are documented if writes are involved
