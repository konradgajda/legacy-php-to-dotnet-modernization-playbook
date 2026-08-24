# Technology-Agnostic Modernization Core

This playbook uses legacy PHP and ASP.NET Core as a concrete reference implementation. The core method does not depend on either technology. Source and target stacks can change while the risk, evidence, architecture, verification, transition, and learning rules remain stable.

## Business Objective

The objective is not to translate the most code or close the most endpoints. It is to replace business capabilities with minimum unacceptable risk while increasing the organization's ability to perform the next replacement more safely and efficiently.

Every migration increment should therefore:

- Preserve or deliberately change observable business behavior.
- Limit blast radius and remain reversible until evidence permits otherwise.
- Integrate into the target system rather than become an isolated replacement island.
- Produce evidence that supports an explicit release decision.
- Convert mistakes and rework into durable factory improvements.
- Improve maintainability and performance at a controlled cadence.
- Lower the measured blast radius and cost of a representative future change.

## Kernel, Profiles, Slices, and Evidence

| Layer | Stability | Responsibility |
| --- | --- | --- |
| Migration kernel | Stable across technologies | Risk model, discovery, traceability, fit-gap, verification, rollout, recovery, governance, and learning |
| Request context | Versioned per owner-approved run | Objective, domains, workspaces, profiles, data policy, autonomy, budgets, gates, stop conditions, and outputs |
| Source profile | Replaceable per source stack | Route, dependency, schema, job, UI, runtime, and behavior extraction |
| Target profile | Replaceable per target stack | Application architecture, dependencies, coding conventions, runtime behavior, tests, and validators |
| Platform profile | Optional and replaceable per approved delivery platform | Artifact, configuration, deployment, promotion, rollback, operational controls, and evidence |
| Implementation pack | Replaceable per source, target, and workload pairing | Executable workflow, schemas, templates, harnesses, generators, and specialized validators |
| Migration slice | Short-lived delivery unit | One bounded business capability moved through the kernel using selected profiles |
| Evidence system | Accumulates across slices | Observations, comparisons, decisions, defects, performance, recovery, and lessons |

Examples of source profiles include PHP/Laravel, Java/Spring, .NET Framework, COBOL, or a proprietary platform. Examples of target profiles include ASP.NET Core, Spring Boot, Node.js, a managed SaaS capability, or a packaged replacement. The kernel should not change merely because those selections change.

Technology-agnostic does not mean purpose-agnostic. This kernel remains the modernization method.
The surrounding task runtime, budgets, private-workspace boundary, model routing, audit, and human
controls may also serve a greenfield delivery job, but that job must select its own implementation
pack and must not inherit legacy characterization, coexistence, or cutover rules by accident.

A platform profile is selected only when delivery realization is in scope and approved. It keeps
application architecture independent from organization-specific pipeline, cluster, hosting, and
service-management choices while making their required contracts and evidence explicit.

An implementation pack binds compatible profiles to one workload shape without redefining the
kernel. HTTP APIs, event-driven flows, batch workloads, and UIs may need different contracts,
harnesses, generators, and validators even when they share source or target technologies.

```mermaid
flowchart LR
    Objective[Business objective and risk tolerance] --> Kernel[Technology-agnostic migration kernel]
    Request[Validated request context] --> Slice[Integrated migration slice]
    Source[Versioned source profile] --> Slice[Integrated migration slice]
    Target[Versioned target profile] --> Slice
    Platform[Optional platform profile] --> Slice
    Kernel --> Slice
    Slice --> Evidence[Verification and operational evidence]
    Evidence --> Decision{Release decision}
    Decision -->|Advance| Integration[Integrate and observe]
    Decision -->|Repair| Slice
    Integration --> Learning[Classify lessons and rework]
    Learning --> Assets[Update profiles, tests, templates, generators, and validators]
    Assets --> Slice
```

## A Slice Is a Delivery Boundary, Not an Architecture Boundary

A migration slice should be independently specifiable, testable, deployable, observable, and reversible. It should not create its own private architecture when the target solution already provides the capability.

Before implementation, each slice must answer:

1. Which business capability and observable contract are moving?
2. Which existing target modules, domain rules, contracts, adapters, and shared services already apply?
3. Which behavior is genuinely common and which only appears similar?
4. What dependencies or ownership boundaries will the slice change?
5. What evidence will permit promotion, rollback, consolidation, or optimization?

Integrate through approved extension points and target-profile dependencies. Run solution-wide regression and architecture checks, not only slice-local tests.

## Establish Testability Before Implementation

The first implementation decision is how the replacement can be shown to be wrong. Do not start target coding until the slice has a reviewed way to exercise its highest-risk behavior and evaluate the result.

For each endpoint, screen, job, event flow, or feature:

1. Identify observable behavior, side effects, failure modes, and the risks that need evidence.
2. Build the smallest reusable harness, deterministic fixtures, oracle or canonical comparer, and evidence capture needed to exercise them.
3. Run the harness against the legacy capability to establish a characterized baseline. Separate observed behavior from the intended contract; explicitly preserve, correct, or approve each known quirk.
4. Demonstrate that the harness rejects a controlled known-bad result, mutation, fixture, or fault. A test that has only been observed passing is not yet trusted to detect regression.
5. Record the commands, environment assumptions, fixture version, expected evidence, and limitations. Review this test strategy before target implementation begins.

When a source profile uses database-first discovery, keep its generated schema/ORM snapshot in the
analysis boundary. Version documentation, source-derived contracts, and generated metadata as
hypotheses; confirm or correct them against the runnable source system. Only after design approval
may a target profile regenerate persistence adapters inside target code. Never derive public
contracts or domain boundaries automatically from generated persistence types.
6. Run the same contract-level checks against the target as it is implemented. Add a reproducing test before fixing each newly discovered defect.

If meaningful pre-implementation testing is not feasible, record a fit-gap with compensating controls and explicit risk acceptance. Do not silently defer all verification until after coding.

Once a slice is accepted, retain its tests and sanitized fixtures as regression assets. Tier them by cost: run fast deterministic checks on each change, broader integration and differential suites before merge, and expensive load, resilience, recovery, or end-to-end suites at profile-defined gates. Refactoring starts from a green baseline and must preserve it after each small step.

## Use Git as a Change-Control System

Use version control from discovery onward, not only when implementation is complete:

- Record the starting revision and working-tree state for every slice.
- Isolate the slice on a branch or worktree according to repository policy.
- Make the specification, test harness, sanitized fixtures, baseline, and test commands the first reviewable change. Target implementation follows the testability review.
- Keep commits cohesive, reviewable, and independently revertible. Do not mix unrelated cleanup, generated output, behavior changes, and broad refactoring without an explicit review plan.
- Inspect the diff and run the appropriate test tier before each checkpoint. Use pull requests and required checks for independent review.
- During larger refactoring, begin from a green revision, change one behavior-preserving step at a time, rerun regression checks, and checkpoint frequently enough for review, revert, and bisect to remain useful.
- Store traceability metadata and sanitized evidence references in Git; keep credentials, personal data, production payloads, and restricted evidence out of the repository.

Git makes code and test changes reviewable and recoverable. It does not replace deployment rollback, database recovery, reconciliation, configuration history, or evidence retention controls.

## Reuse Without Increasing Risk

Reuse is valuable when behavior, ownership, lifecycle, security, and non-functional requirements are genuinely shared. Reuse is dangerous when superficial similarity hides different business meaning or when a shared component expands the blast radius of an uncertain migration.

Use this decision rule:

| Evidence | Action |
| --- | --- |
| Same semantics, owner, lifecycle, and operational requirements | Reuse or extend the existing target capability |
| Similar behavior with unresolved differences | Keep a narrow local implementation and record the fit-gap |
| Repetition confirmed across multiple slices | Consolidate during the next integration review |
| Existing shared code violates the target profile or required behavior | Improve it through an owned architectural change, not a slice-specific bypass |

Temporary duplication can be safer than a premature abstraction. It must remain visible, owned, and scheduled for review rather than becoming accidental permanent duplication.

## Evidence Becomes a First-Class Lesson

Raw evidence is not yet a lesson. A useful learning chain is:

```text
Observation -> Classified finding -> Root cause -> Generalized lesson
            -> Changed control -> Validation -> Versioned factory asset
```

A lesson record should contain:

- Migration and evidence identifiers.
- Expected and observed behavior.
- Business, technical, and operational impact.
- Root-cause category: discovery, specification, architecture, implementation, tooling, verification, deployment, or operations.
- Why existing controls did not prevent or detect it earlier.
- The narrow correction for the current slice.
- The generalized prevention or earlier-detection control.
- The profile, template, test, analyzer, generator, checklist, or runbook changed.
- Owner, version, validation evidence, and effective date.
- Applicability to existing in-flight slices.

Do not mark an item as learned merely because it appears in a retrospective. It becomes a factory lesson when a durable control changes or an explicit decision records why no reusable control is appropriate.

## Integration and Optimization Cadence

Correctness and reversibility remain the immediate priority, but postponing all integration and optimization until the end creates a second modernization project. Use three cadences:

### Every Slice

- Search for existing target capabilities before creating new code.
- Integrate through the current target profile and composition model.
- Run slice, solution, architecture, contract, and operational checks.
- Record duplication, workarounds, performance observations, and profile gaps.
- Correct high-risk regressions before promotion.

### Every Migration Wave

- Review repeated code and recurring fit-gaps across completed slices.
- Consolidate only behavior proven to be common.
- Remove obsolete compatibility paths whose criteria are satisfied.
- Analyze query plans, dependency calls, resource use, reliability, and operational toil.
- Optimize measured bottlenecks and update performance baselines.
- Convert repeated review comments and defects into automated controls.

### Every Target-Profile Release

- Review project boundaries, dependencies, platform versions, security controls, deployment defaults, and observability.
- Version architectural changes and assess their effect on in-flight migrations.
- Regenerate or upgrade golden solutions and validators.
- Publish adoption, compatibility, and rollback guidance.

Optimization must be evidence-driven. Avoid speculative rewrites during parity work, but do not use parity as an excuse to preserve demonstrably harmful target behavior indefinitely.

## Learning Metrics

Measure whether the factory is becoming safer, not merely faster:

- Repeated-defect rate by root-cause category.
- Time from evidence capture to control improvement.
- Percentage of lessons converted into executable controls.
- Rework caused by profile, specification, or discovery gaps.
- Reuse accepted without behavioral regression.
- Temporary duplication created, consolidated, and overdue.
- Performance regressions detected before and after cutover.
- Rollback and recovery rehearsal outcomes.
- Factory asset versions adopted by active migrations.

Faster delivery is valuable only when risk and repeated mistakes do not increase.

## Applying This Repository

Use the technology-agnostic kernel for every modernization. Treat the PHP discovery and translation examples, ASP.NET Core architecture profile, EF Core guidance, Blazor chapter, LINQPad workflow, and golden .NET solution as one replaceable source/target profile pair.

For another technology combination:

1. Keep the kernel, templates, evidence model, quality gates, and learning process.
2. Replace source-specific extractors and behavior probes.
3. Define and version a target architecture profile and golden solution.
4. Implement equivalent architecture, contract, security, and operational validators.
5. Pilot the profiles on a small representative walking skeleton and feed evidence back into factory assets.
