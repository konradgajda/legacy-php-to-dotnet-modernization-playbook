# API Compatibility Principles

## Priority rule

During the first migration phase, external API compatibility has higher priority than internal elegance.

## Principles

- preserve route and method semantics unless a change is approved
- preserve status code behavior where consumers rely on it
- preserve response shapes, field names, and important null/default behavior
- preserve authentication outcomes and error envelope expectations
- document every intentional behavior change explicitly
- defer non-essential redesign until parity is protected

## Acceptable exceptions

Behavior can change only when the change is:

- intentional
- documented
- reviewed for consumer impact
- covered by rollout and fallback planning
