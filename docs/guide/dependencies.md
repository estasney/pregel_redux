# Dependencies

A node parameter can get a value from a provider.

```python
--8 < --"docs/examples/depends.py"
```

## Providers

| Provider | Cleanup |
|---|---|
| Function | None |
| Async function | None |
| Generator | Code after `yield` |
| Async generator | Code after `yield` |

A provider can request other providers.

## Scope

| Scope | One value for each |
|---|---|
| `Scope.node` | Node call. Default |
| `Scope.run` | Run |

## Overrides

`compile({provider: replacement})` replaces a provider. Use in tests.

## Supplied values

A node can request these by type.

| Type | Value | Graph |
|---|---|---|
| `StateDep[T]` | State | All |
| `Received[T]` | Message value | Persistent |
| `StreamWriter` | Writer for custom stream parts | All |
| `RunTarget` | Thread and start checkpoint | Persistent |
| `ShutdownSignal` | Shutdown state of the run | Persistent |
