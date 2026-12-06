# Streaming

`stream` and `astream` yield one part for each event.

```python
--8 < --"docs/examples/stream.py"
```

## Parts

| Part | Event |
|---|---|
| `TaskStartPart` | Task started |
| `TaskResultPart` | Task finished |
| `UpdatesPart` | Node wrote values |
| `ValuesPart` | Step finished. Full state |
| `CustomPart` | Node called `StreamWriter` |
| `CheckpointPart` | Checkpoint saved |
| `WaitingPart` | Run waits for a message |
| `StoppedPart` | Run stopped |
| `ChildPart` | Part from a child graph |

## Shutdown

```python
with graceful_shutdown(grace_period=10) as signal:
    graph.invoke(input, "thread-1", signal=signal)
```

- First `SIGINT` or `SIGTERM` stops the run after the current step.
- Second signal cancels the tasks. The run raises `RunAborted`.
- `ShutdownController` does the same without OS signals.
