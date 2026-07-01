# Confidentiality Rules

This repository must stay sanitized even when private.

## Never include

- real client names or organization names
- internal system names or repository names
- production or non-public URLs
- credentials, secrets, tokens, certificates, or keys
- database names, schema names, or table names from client systems
- real endpoint paths, IP addresses, hostnames, or queue names
- screenshots from internal tools or environments
- copied proprietary code or configuration
- business-sensitive operational details

## Always use placeholders

Use neutral placeholders consistently:

- `LegacySystem`
- `LegacyApi`
- `TargetApi`
- `ExampleEndpoint`
- `ExampleDatabase`
- `ExampleConsumer`
- `ExampleTable`
- `ExampleQueue`

## Sanitization checklist

- replace proper nouns with neutral placeholders
- generalize numeric values if they reveal sensitive scale
- summarize logic instead of copying source code
- describe patterns, not client-specific implementations
- remove identifiers from logs, payload examples, and diagrams

## Publication safety rule

Assume any file may later be reused as the basis of a sanitized internal presentation or public article. Write accordingly from the first day.
