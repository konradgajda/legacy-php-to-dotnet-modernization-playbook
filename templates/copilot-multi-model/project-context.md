# Private project context — fill before execution

Copy to `.github/copilot-project-context.md` in the owning repository. Replace every `TODO` with
verified information, or an explicit not-applicable decision with rationale. Do not commit a completed
customer copy to the public playbook. Missing required checks block acceptance.

## Project and boundaries

- Task type (feature, defect, refactoring, migration, documentation or other): TODO
- Languages, frameworks, runtimes and repository conventions: TODO
- Architecture/dependency rules and authoritative requirements: TODO
- Optional profiles, implementation pack or required skills (if used): TODO
- Approved working directories; excluded or sensitive materials: TODO
- Starting revision/state and synthetic or approved sanitized fixtures: TODO
- Task specification and acceptance criteria: TODO
- Approved decisions, owner and unresolved fit-gaps: TODO

## Migration or compatibility extension ? only when applicable

For other task types, mark this section not applicable.

- Source/target profiles and legacy baseline access: TODO
- Baseline tests and controlled known-bad harness evidence: TODO
- Approved differences, single writer / safe comparison / recovery constraints: TODO

## Verified validation commands

Record working directory, exact command, prerequisites, expected success evidence and responsible owner.
Never put credentials or production data in command examples. Choose applicable gates according
to task risk and repository rules; mark others not applicable with a reason.

| Gate | Working directory and command | Evidence / owner |
| --- | --- | --- |
| Format changed files | TODO | TODO |
| Build | TODO | TODO |
| Unit and integration tests | TODO | TODO |
| Legacy baseline and parity (migration/compatibility only) | TODO | TODO |
| Controlled known-bad harness check (migration or explicit project gate) | TODO | TODO |
| Architecture and contracts | TODO | TODO |
| Recovery / applicable security / publication checks | TODO | TODO |

## Model assignments

- Account-visible names and ordered fallback lists for each role: TODO
- Assignment date and runtime verification result: TODO
- Escalation model and how the worker assignment is changed: TODO
- Review triggers (retirement, access changes, quality regressions, new candidate): TODO

## Per-task handoff

- Requirement and approved scope: TODO
- Relevant files, baseline and allowed changes: TODO
- Acceptance criteria and expected checks: TODO
- Validation evidence and unresolved issues: TODO
- Previous approaches, findings and unsuccessful review-cycle count: TODO
