# Publication Safety and Data Ownership

This repository is intended to be public. Reusable migration guidance must be separated from material owned by customers, employers, or partners.

## Never Commit

- Internal wiki, ticket, document-management, source-control, CI, monitoring, or cloud-console URLs.
- Customer or organization names when they identify a real engagement.
- Internal hostnames, DNS names, IP addresses, resource groups, account names, project codes, or topology.
- Credentials, tokens, certificates, private keys, connection strings, or secret names that reveal internal structure.
- Production or production-derived data, including personal data.
- Proprietary source code, database dumps, screenshots, diagrams, templates, or design documents.
- Meeting notes, audit reports, or generated customer deliverables.
- Email addresses or names of people who have not agreed to publication.

## Safe Public Alternatives

- Replace real systems with neutral roles such as `Legacy API`, `Target API`, `Identity Provider`, and `Database A`.
- Use reserved domains such as `example.com` and non-routable example addresses.
- Use synthetic records generated specifically for documentation.
- Rewrite lessons from first principles instead of redacting a copied internal document.
- Publish empty templates, not completed customer documents.
- Describe architecture patterns without internal resource identifiers or network layout.

## Review Checklist

Before staging changes:

- [ ] Run a case-insensitive search for organization, customer, project, and product names.
- [ ] Search for internal domains, repository URLs, email addresses, hostnames, and project codes.
- [ ] Search for `password`, `secret`, `token`, `key`, `certificate`, and connection-string patterns.
- [ ] Inspect binaries and office documents separately; text search cannot reliably audit them.
- [ ] Confirm all examples use synthetic data.
- [ ] Confirm copied material has a license compatible with this repository.
- [ ] Confirm every contributor has permission to publish their contribution.
- [ ] Review the staged diff, not only the working tree.
- [ ] Run a secret scanner before pushing.

## Suggested Commands

```bash
git diff --cached --check
git diff --cached --name-only
git grep -ni -E 'customer-name|internal-domain|project-code'
git grep -ni -E 'password|secret|token|api[_ -]?key|private key|connectionstring'
```

Use a dedicated secret scanner such as Gitleaks or TruffleHog in CI. Pattern searches are a supplement, not a replacement.

For a deterministic repository check, add private organization or customer terms to the ignored
`.publication-denylist.local` file or `PUBLICATION_DENYLIST` environment variable, then run:

```bash
python3 scripts/validate_publication.py .
```

This scanner rejects common workstation paths, private URLs, private-key markers, selected token
patterns, and configured private terms. It supplements the required provenance, licensing, binary,
history, and staged-diff review; it cannot prove that publication is authorized.

## If Sensitive Material Was Committed

1. Stop sharing or pushing the repository.
2. Notify the material owner and follow their incident process.
3. Revoke exposed credentials immediately; deleting a file does not revoke a secret.
4. Remove the material from Git history with an approved history-rewrite tool.
5. Force-push only after coordinating with every repository user.
6. Verify mirrors, forks, CI artifacts, package registries, and caches.
7. Record the preventive control added afterward.

If the material exists only as an untracked file, move it to the owning organization’s approved repository, verify the copy, delete the public-repository copy, and add an ignore rule to prevent recurrence.
