# Authentication and Authorization Coexistence

Identity is a shared production dependency during a strangler migration. Define one coexistence contract before moving endpoints or pages; do not let PHP and .NET infer different meanings from the same user, token, session, role, or permission.

## Inventory the Current Trust Model

Record evidence for:

- Login, refresh, logout, password reset, impersonation, and service-to-service flows.
- Session identifiers, cookies, token formats, signing and encryption keys, issuers, audiences, and lifetimes.
- User identifiers, tenant identifiers, roles, permissions, claims, and authorization lookup sources.
- Revocation, account disablement, lockout, MFA, clock skew, and emergency access behavior.
- Browser origins, cookie domains, `SameSite`, `Secure`, CSRF, and CORS behavior.
- Machine identities, scheduled jobs, webhooks, and integration credentials.

Capture observed `401`, `403`, redirect, challenge, and error-body behavior. Never store live tokens, cookies, keys, or personal data in migration artifacts.

## Select One Coexistence Model

| Model | Use when | Primary risks | Exit direction |
| --- | --- | --- | --- |
| Shared OpenID Connect identity provider | Both applications can delegate authentication | Claims or authorization semantics may still differ | Preferred long-term model |
| Shared signed access tokens | Both runtimes can validate the same token contract | Rotation, revocation, audience, algorithm, and clock-skew mismatch | Move issuance to one trusted authority |
| Shared server-side session store | A temporary bridge is required for session-based PHP | Serialization coupling, session fixation, cookie protection, and logout propagation | Replace with standards-based federation |
| Token or session exchange | Legacy credentials must be converted at a controlled boundary | Replay, confused-deputy, and exchange-service availability | Retire exchange after legacy removal |

Do not make two applications independent token issuers for the same audience. Do not share raw session storage until both runtimes have compatible serialization and protection semantics.

## Coexistence Contract

Document these decisions in an organization-owned design record:

| Area | Required decision |
| --- | --- |
| Authority | Which system authenticates users and issues credentials? |
| Validation | Allowed issuers, audiences, algorithms, keys, lifetimes, and clock skew |
| Rotation | Overlap window, key distribution, rollback, and emergency revocation |
| Identity mapping | Stable subject and tenant identifiers across both systems |
| Claims | Canonical claim names, types, defaults, and transformation ownership |
| Authorization | Source of roles and permissions, evaluation order, and deny behavior |
| Browser security | Cookie scope and flags, CSRF protection, CORS origins, and redirect allowlist |
| Logout | Local and global logout, refresh-token revocation, and propagation time |
| Failure mode | Behavior when the identity provider, session store, or key source is unavailable |
| Telemetry | Correlation fields and redacted auth-failure reason codes |

Prefer stable opaque identifiers over email addresses or display names. Normalize claims once at the authentication boundary; domain and application code should consume a canonical current-user abstraction rather than parse framework claims repeatedly.

## Prove Authorization Parity

Build a matrix for each migrated capability:

| Scenario | Evidence |
| --- | --- |
| Missing, malformed, expired, wrong-issuer, and wrong-audience credential | Status, challenge headers, and body match the approved contract |
| Disabled, locked, or deleted account | Both systems deny consistently |
| Each role and permission combination | Allow and deny decisions match |
| Tenant boundary | Cross-tenant access is denied and audited |
| Refresh and key rotation | Old and new keys behave correctly throughout the overlap window |
| Logout and revocation | Access ends within the approved propagation time |
| Identity dependency outage | Fail-open or fail-closed behavior matches the approved risk decision |

Test authorization independently from UI visibility. A hidden button is not an authorization control.

## Rollout and Removal

1. Establish one identity authority and canonical claims contract.
2. Run passive validation telemetry without changing authorization decisions where possible.
3. Compare authentication and authorization outcomes over synthetic and approved scenarios.
4. Move endpoints or pages only after the parity matrix passes.
5. Monitor challenge rates, deny rates, claim-mapping failures, refresh failures, and logout lag.
6. Retire session bridges, exchange services, duplicate keys, and legacy identity code after the final rollback window.

## Exit Criteria

- [ ] Authority, validation, rotation, logout, and failure semantics are approved.
- [ ] Claims and permission mappings have named owners.
- [ ] Browser and service-to-service flows are covered.
- [ ] Authorization parity tests pass for allow and deny cases.
- [ ] Secrets are externalized, rotated, and auditable.
- [ ] Temporary bridges have removal criteria.
