# Prompt Library

Use or adapt the following prompt starters.

## Prompt categories

- analyzing a PHP file
- extracting endpoint behavior
- identifying database dependencies
- finding hidden business rules
- creating Mermaid diagrams
- generating ASP.NET Core DTOs
- generating service skeletons
- creating old-vs-new comparison tests
- reviewing semantic drift
- reviewing security concerns
- preparing sanitized LinkedIn notes

## Prompt starter snippets

### Database dependency discovery
```text
Review the provided PHP source and configuration excerpts. Identify database reads, writes, joins, stored procedure usage, transaction boundaries, and any likely tables or views. Separate facts from assumptions, list unknowns, avoid inventing behavior, preserve legacy behavior unless explicitly changed, and flag risky PHP-to-C# semantic differences.
```

### Hidden business rule extraction
```text
Analyze the provided endpoint implementation and summarize likely business rules, branching conditions, default values, special-case handling, and side effects. Be conservative, separate facts from assumptions, list unknowns, do not invent behavior, preserve legacy behavior unless explicitly changed, and flag risky PHP-to-C# semantic differences.
```

### Mermaid diagram generation
```text
Create a Mermaid diagram that explains the sanitized request flow, dependencies, and comparison points for this migration slice. Use placeholders only. Be conservative, separate facts from assumptions, list unknowns, avoid inventing behavior, preserve legacy behavior unless explicitly changed, and flag risky PHP-to-C# semantic differences where the diagram should call attention to them.
```

### ASP.NET Core DTO generation
```text
Generate ASP.NET Core request and response DTO skeletons from the documented endpoint behavior. Be conservative, separate facts from assumptions, list unknowns, avoid inventing behavior, preserve legacy behavior unless explicitly changed, and flag risky PHP-to-C# semantic differences such as null handling, numeric conversions, and date parsing.
```

### Service skeleton generation
```text
Generate a pragmatic ASP.NET Core application service skeleton that preserves the documented legacy behavior. Be conservative, separate facts from assumptions, list unknowns, avoid inventing business rules, preserve legacy behavior unless explicitly changed, and flag risky PHP-to-C# semantic differences.
```

### Security review
```text
Review the migration slice for security concerns including authentication, authorization, input validation, sensitive logging, configuration handling, and side-effect safety. Be conservative, separate facts from assumptions, list unknowns, avoid inventing behavior, preserve legacy behavior unless explicitly changed, and flag risky PHP-to-C# semantic differences.
```

### Sanitized LinkedIn note preparation
```text
Turn the provided sanitized migration notes into professional LinkedIn article notes for a senior engineering audience. Keep all placeholders sanitized, be conservative, separate facts from assumptions, list unknowns, avoid inventing behavior, preserve legacy behavior unless explicitly changed, and flag risky PHP-to-C# semantic differences if they are central to the lesson.
```

## Shared prompt footer

Always append:

> Be conservative. Separate facts from assumptions. List unknowns. Do not invent behavior. Preserve legacy behavior unless explicitly changed. Flag risky PHP-to-C# semantic differences.
