# Shared agent instructions — merge with existing target rules

- Quality and acceptance criteria take precedence over model cost. Expand context and tests whenever
  correctness requires it. Escalate uncertainty instead of guessing or weakening assertions.
- Read `.github/copilot-project-context.md` and follow its repository conventions, applicable project rules,
  required skills and verified commands. Profiles and implementation packs apply only if selected. Report unresolved required entries before dependent work.
- Small, understood, low-risk work can use implementer directly. Substantial or high-risk changes
  require orchestrator and independent reviewer, even when the diff is small.
- Obtain owner approval for new architecture, public contract, schema, security or material behavior
  decisions outside the approved scope. Do not ask again for decisions already explicitly authorized.
- For migration work only, before replacement implementation, require a reviewed legacy-baseline test strategy and
  evidence that its harness detects a controlled known-bad result. Preserve accepted regression tests.
- For new functionality, derive expected behavior from requirements and acceptance criteria. For
  compatibility work, use observed behavior and approved differences; manually maintained interface
  documentation is not automatically authoritative. During coexistence keep one authoritative writer
  and never duplicate live write effects for comparison.
- Search narrowly first, then expand to relevant dependencies. Avoid full-repository dumps and
  repeated logs. No fixed context cap and no omission of necessary verification for cost reasons.
- Keep focused diffs and preserve unrelated changes. Add a reproducer before fixing a discovered
  defect. Format changed files and run applicable project gates on the final changed inputs.
- Report commands, outcomes, warnings and unverified criteria. Build success alone is insufficient.
  Reuse check results only when their inputs remain unchanged. Do not invent commands or evidence.
- At most two unsuccessful implementation-review cycles, then escalate with a reproducer and
  proposed next step. Never interpret the retry limit as approval of an incomplete result.
- Use only approved workspaces and sanitized fixtures. Do not commit, push, deploy, rewrite history
  or change dependencies without task authorization. Keep organization data out of public templates.
