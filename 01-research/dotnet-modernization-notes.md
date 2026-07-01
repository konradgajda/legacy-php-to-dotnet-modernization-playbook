# .NET Modernization Notes

## Pragmatic principles

- use ASP.NET Core capabilities that improve delivery clarity without over-engineering
- keep the public contract stable even if internal layering is still evolving
- prefer explicit DTOs and explicit mapping over accidental serializer behavior
- make validation and error handling predictable and testable
- add observability early enough to support comparison and rollback decisions

## Topics to research per endpoint slice

- route and parameter binding behavior
- serializer settings and casing rules
- nullable reference type implications
- authentication middleware flow
- exception-to-response mapping
- time and timezone handling
- database transaction boundaries
