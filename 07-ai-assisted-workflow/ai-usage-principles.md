# AI Usage Principles

## AI can help with

- summarizing PHP code structure
- extracting likely endpoint behavior from source and runtime evidence
- drafting DTOs, diagrams, and service skeletons
- generating test ideas and review checklists
- highlighting semantic-drift and security concerns

## AI must not do

- invent undocumented behavior
- replace runtime evidence
- replace human review for risky contract decisions
- introduce client-specific details into sanitized notes

## Standard instruction block

Use this guidance in AI prompts:

- be conservative
- separate facts from assumptions
- list unknowns explicitly
- avoid inventing behavior
- preserve legacy behavior unless explicitly changed
- flag risky PHP-to-C# semantic differences
