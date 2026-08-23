# Greenfield Website v1 Implementation Pack

Status: contract pilot. This pack defines the minimum safe contract for producing a review-ready
website from owner-approved materials and an owner-approved project template. It is deliberately
framework-neutral: the template defines the framework, build system, design tokens, and deployment
shape.

The pack may be selected only when:

- Content, brand assets, reference designs, fonts, images, and the template have explicit usage
  approval and precedence.
- The template has deterministic install, build, lint, test, accessibility, and visual-regression
  commands, or an explicit reviewed fit-gap records their owner and completion gate.
- The design direction, responsive breakpoints, browser support, accessibility threshold, privacy
  constraints, analytics behavior, and success criteria are resolved.
- The quality harness has demonstrated a controlled known-bad failure before unattended writes.
- Work occurs in an isolated target worktree; source materials and the template remain read-only.
- Merge, deployment, domain/DNS changes, external publication, production access, credential entry,
  purchases, and client communication remain human-controlled.

The synthetic request at
`factory/templates/factory-job-request.website.example.yaml` demonstrates the common envelope. A
real request, pricing catalog, materials, generated site, screenshots, evidence, and reports remain
in the private project WSL and must not be committed to this public repository.

This pilot does not invent missing copy, legal claims, testimonials, customer identities, licensed
assets, design approval, or deployment infrastructure. It stops and reports a fit-gap when the
owner-approved template cannot provide the required deterministic gates.
