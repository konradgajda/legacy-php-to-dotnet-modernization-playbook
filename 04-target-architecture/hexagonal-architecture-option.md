# Hexagonal Architecture Option

Hexagonal architecture can help isolate external dependencies and make replacement strategies clearer.

## Fit for migration

- useful when the legacy API depends on unstable or numerous external systems
- helpful when side effects must be abstracted behind explicit ports
- good for testing application logic without infrastructure noise

## Migration caution

Do not let port-and-adapter design obscure the actual public API compatibility work. The external HTTP contract remains the first priority.
