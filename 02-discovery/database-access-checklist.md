# Database Access Checklist

Use this checklist to confirm safe and appropriate discovery access.

- [ ] Read access to schema metadata is confirmed
- [ ] Table and view dependency discovery path is confirmed
- [ ] Stored procedures, functions, and triggers can be inspected if used
- [ ] Non-production data access rules are understood
- [ ] Timezone and collation settings are known
- [ ] Numeric precision and scale behavior are documented
- [ ] Transaction behavior and isolation level defaults are known
- [ ] Audit tables or side-effect tables are identified
- [ ] Query logging or tracing options are understood
- [ ] Access limitations and unknowns are recorded

## Notes

Do not record real database names or table names in this repository. Use placeholders such as `ExampleDatabase` and `ExampleTable`.
