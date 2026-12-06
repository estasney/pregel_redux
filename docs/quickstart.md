# Quickstart

```mermaid
flowchart LR
    start([start]) --> classify
    classify -->|digits| math
    classify -->|other| chat
    math --> stop([end])
    chat --> stop
```

```python
--8 < --"docs/examples/route.py"
```

## Parts

| Part | Job |
|---|---|
| `Update` | What a node returns. All keys optional. |
| `State` | What a node reads. Each key is a channel. |
| `Output` | What `invoke` returns. |
| `Reducer` | Merges writes to `log`. |
| `Command` | Writes and routes in one return. |
| `Literal["math", "chat"]` | Routes of `classify`. `compile` checks each name. |
| `Endpoint.start`, `Endpoint.end` | Start and end of the graph. |

## Steps

1. Write the state types.
2. Write one function for each node.
3. Add the nodes to a `StateGraph`.
4. Add the edges.
5. Call `compile`.
6. Call `invoke`.
