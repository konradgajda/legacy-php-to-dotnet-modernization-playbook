# Sources

Track the sources used to inform migration decisions.

| Source type | Title or link | Relevance | Notes |
|---|---|---|---|
| Official documentation | ASP.NET Core Web API docs | Target implementation guidance | Focus on routing, validation, auth, and observability |
| Official documentation | PHP language docs | Legacy semantic reference | Use for behavior verification, not assumptions |
| Official documentation | JSON / HTTP RFC references | Contract behavior | Useful for serialization and status code decisions |
| Internal sanitized notes | LegacyApi observations | Behavioral evidence | Do not include raw proprietary details |
| Book / article | Example modernization pattern | Delivery strategy | Record why it matters |

## Source handling rules

- distinguish observed behavior from recommended design
- prefer primary sources for language/runtime behavior
- mark any second-hand claim as unverified until confirmed
