# Dependency Map Template

## Dependency Summary

| Dependency | Type | Direction | Purpose | Failure impact | Fallback | Notes |
|---|---|---|---|---|---|---|
| ExampleDatabase | Database | Outbound | Reads example records | High | None | Replace with real sanitized summary |
| ExampleConsumer | Consumer | Inbound | Calls ExampleEndpoint | Medium | Manual coordination | |
| ExampleService | HTTP / Queue / File | Outbound | Sends side-effect message | High | Retry / manual recovery | |

## Mapping prompts

- What does this dependency provide or consume?
- Is it synchronous or asynchronous?
- Does it influence response shape, timing, or status code?
- What happens if it is unavailable?
- Is the dependency visible in code, configuration, or operations only?
