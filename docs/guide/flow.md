# Flow

## Edge

```python
builder.add_edge(Endpoint.start, "a")
builder.add_edge("a", "b")
builder.add_edge("b", Endpoint.end)
```

## Route

A node returns `Command`. `goto` names the next node.

```python
def classify(state: State) -> Command[Literal["math", "chat"]]:
    route = "math" if state["question"].isdigit() else "chat"
    return Command(update={"log": [route]}, goto=route)
```

## Fan out

`Send` runs a node with its own input. One `Send` is one task.

```python
--8 < --"docs/examples/fan_out.py"
```

## Join

A tuple of sources makes a join. `summarize` runs after `fetch_a` and `fetch_b` finish.

```python
--8 < --"docs/examples/join.py"
```

## Subgraph

Pass a `StateGraph` to `add_node`. The child graph runs as one node.

## Defer

`add_node(..., defer=True)` runs the node only when no other node is ready.

## Step limit

A run stops with `RuntimeError` after 25 steps. Change it with `step_limit` or `PREGEL_REDUX_STEP_LIMIT`.
