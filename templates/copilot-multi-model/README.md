# Technology-agnostic Copilot agent starter bundle

Follow the [setup and usage guide](../../docs/07a-copilot-multi-model-workflow.md).
Use these templates for any language or framework: new features, defect fixes, refactoring or
migrations. They require Copilot in VS Code, but no specific application stack, Factory pack or
legacy system. They are not active agents for this playbook.

| Source | Destination in the target repository |
| --- | --- |
| [.github/agents/orchestrator.agent.md](.github/agents/orchestrator.agent.md) | `.github/agents/orchestrator.agent.md` |
| [.github/agents/implementer.agent.md](.github/agents/implementer.agent.md) | `.github/agents/implementer.agent.md` |
| [.github/agents/test-writer.agent.md](.github/agents/test-writer.agent.md) | `.github/agents/test-writer.agent.md` |
| [.github/agents/reviewer.agent.md](.github/agents/reviewer.agent.md) | `.github/agents/reviewer.agent.md` |
| [.github/copilot-instructions.md](.github/copilot-instructions.md) | Merge into `.github/copilot-instructions.md` |
| [project-context.md](project-context.md) | Fill privately as `.github/copilot-project-context.md` |

Model placeholders are comments, not valid model identifiers. Bind all roles to models offered by
the target installation and enable worker invocation only after setup. Review tool IDs and actual
runtime routing. Keep the existing target instructions and specialized agents; this bundle supplements
project rules rather than replacing them. Apply any selected implementation pack only when relevant.

Example first request, after setup:

> Using orchestrator, inspect the task requirements and project context. Propose acceptance criteria,
> a risk-based test strategy and a focused implementation plan using existing repository conventions.
> Identify any decisions requiring approval, then delegate the agreed work.

For a migration task, additionally request the reviewed legacy baseline and controlled known-bad
harness demonstration required by the modernization playbook before replacement implementation.

Keep completed context and evidence in the owning organization's repository. Do not copy them back
into this public starter bundle.
