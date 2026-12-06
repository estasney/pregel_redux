# State

State is a typed mapping. Each key is a channel.

## Schema

`TypedDict`, dataclass and Pydantic model all work.

```python
class Update(TypedDict, total=False):
    answer: str
    log: Annotated[list[str], Reducer(add, initial_factory=list)]


class State(Update):
    question: str
```

## Writes

A node returns a mapping. Each key is one write.

| Channel | One write in a step | Two writes in a step |
|---|---|---|
| No reducer | Replaces the value | `ValueError` |
| `Reducer` | Calls the reducer | Calls the reducer for each write |

## Reducer

```python
Reducer(add, initial_factory=list)
Reducer(append_one, initial_factory=list, update_type=str)
```

- `function` takes the value and one update. It returns the new value.
- Give `initial` or `initial_factory`. Not both.
- Give `update_type` when one update has another type than the value.

## Overwrite

`Overwrite(value)` replaces the value. The reducer does not run. An input cannot hold an `Overwrite`.
