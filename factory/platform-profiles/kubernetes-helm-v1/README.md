# Kubernetes and Helm Platform Profile v1

This optional profile turns platform delivery into a versioned, reviewable contract without
publishing one organization's pipelines or infrastructure. It applies only after the target owner
approves Kubernetes and Helm and records a `fit`, `adapt`, or `reject` decision.

The profile deliberately separates four concerns:

- The target profile defines application architecture and runtime behavior.
- The platform profile defines the deployable artifact, Helm and Kubernetes controls, promotion,
  rollback, and evidence.
- The implementation pack defines how a migration slice produces and verifies the required inputs.
- The owning organization supplies private environment configuration and its approved pipeline,
  identity, network, cluster, registry, and secret-management integrations.

## Delivery Invariants

1. Build the container image once and promote the same immutable digest.
2. Render and validate the exact chart and values before changing a cluster.
3. Keep non-secret configuration separate from secret references and fail closed on unresolved input.
4. Align startup, readiness, and liveness probes with application behavior and dependency semantics.
5. Verify rollout and externally reachable health before promotion.
6. Record the artifact, configuration, approvals, checks, deployment, and rollback evidence.
7. Treat application rollback, schema compatibility, and data recovery as related but distinct controls.

## Adoption

Copying a pipeline or chart from another project is not adoption. Compare the workload's identity,
networking, ingress, storage, configuration, secret, policy, observability, scaling, availability,
and recovery requirements with [the machine-readable profile](platform-profile.yaml). Record gaps and
owners before authoring deployment assets.

Internal reference implementations may inform this comparison, but their files, identifiers, and
topology remain in their authorized repositories. Public examples must be written from first
principles with synthetic names and values.
