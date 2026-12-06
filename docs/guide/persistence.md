# Persistence

`compile(checkpointer=...)` returns a `PersistentGraph`. It saves a checkpoint after each step.

## Threads

Each run belongs to a thread. `invoke` takes a `thread_id`.

| Result | Meaning | Continue with |
|---|---|---|
| `Finished` | Run ended | New input |
| `Waiting` | A node waits for a message | `Message(value=...)` |
| `Stopped` | Breakpoint or shutdown | `None` |

## Wait for a message

A node with a `Received[T]` parameter waits. Send the value with `Message`.

```python
--8 < --"docs/examples/wait.py"
```

## Breakpoints

```python
builder.compile(checkpointer=..., interrupt_before=["review"])
builder.compile(checkpointer=..., interrupt_after="*")
```

## State

| Method | Job |
|---|---|
| `get_state` | Read the last checkpoint |
| `get_state_history` | Read all checkpoints. Newest first |
| `update_state` | Write values as a node |
| `invoke(..., fork_from=id)` | Run from an old checkpoint |

Each method has an async form with an `a` prefix.

## Storage

| Class | Use |
|---|---|
| `InMemoryCheckpointer` | Tests |
| `SqliteCheckpointer` | One process. Needs the `sqlite` extra |

Implement `Checkpointer` to add a backend.
