# Lesson Record: TODO_REQUIRED

`learning-records.json` is the machine-readable source for lesson status, applicability, changed
control, and verification. Use this document for reviewed reasoning, competing hypotheses, and
organization-neutral explanation. Keep lesson IDs identical in both files.

- Slice/evidence IDs: TODO_REQUIRED
- Date: TODO_REQUIRED
- Owner: TODO_REQUIRED
- Status: observed / root-cause-confirmed / reviewed / generalized / control-updated / revalidated

## Searchable Context

- Symptom/signature and search tags: TODO_REQUIRED
- Capability and failure stage: TODO_REQUIRED
- Source/target runtime, provider, and relevant dependency versions: TODO_REQUIRED
- Preconditions and data-shape characteristics: TODO_REQUIRED
- Prior lesson IDs considered as hypotheses: TODO_REQUIRED or `None`

## Observation

- Expected behavior: TODO_REQUIRED
- Observed behavior: TODO_REQUIRED
- Impact: TODO_REQUIRED
- Root-cause category: discovery / specification / architecture / implementation / tooling / verification / deployment / operations

## Root Cause

- Why it happened: TODO_REQUIRED
- Confidence: confirmed / probable / unresolved
- Evidence that distinguishes the cause from correlation: TODO_REQUIRED
- Competing causes eliminated and how: TODO_REQUIRED or `None`
- Why existing controls did not prevent or detect it earlier: TODO_REQUIRED

## Corrections

- Current-slice correction: TODO_REQUIRED
- Reproducing regression test/evidence: TODO_REQUIRED
- General prevention or earlier-detection rule: TODO_REQUIRED
- Probe a future agent should run early: TODO_REQUIRED
- Applies when / does not apply when: TODO_REQUIRED
- Factory asset changed: profile / template / validator / generator / harness / runbook / explicit decision
- Factory asset path/version: TODO_REQUIRED
- Validation proving the changed control works: TODO_REQUIRED
- Applicability to active migrations: TODO_REQUIRED
- Publication disposition: private evidence / generalized control / not publishable
- Organization-neutral rewrite and provenance reviewer: TODO_REQUIRED

A retrospective observation is not reusable until it is reviewed. It is not complete until a
reusable control changes or an explicit decision explains why the lesson is intentionally local.
