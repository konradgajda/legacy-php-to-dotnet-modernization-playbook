# Configuration Management

## Principles

- keep environment-specific behavior explicit
- avoid hidden defaults that can change contract behavior
- document configuration that affects serialization, auth, routing, timezones, caching, or integrations

## Safe practices

- use standard ASP.NET Core configuration sources
- keep secrets out of this repository
- document placeholders only, never real values
- validate configuration assumptions during rollout rehearsals
