# pregel_redux

Graph runs. Nodes write state. Types checked.

LangGraph-style API. Typed end to end. Python 3.12+.

Docs: https://estasney.github.io/pregel_redux/

## Install

```bash
uv add pregel-redux
uv add 'pregel-redux[sqlite]'  # SQLite checkpointer
```

## Flow

```mermaid
flowchart LR
    start([start]) --> classify
    classify -->|digits| math
    classify -->|other| chat
    math --> stop([end])
    chat --> stop
```

```python
from operator import add
from typing import Annotated, Literal, TypedDict

from pregel_redux import Command, Endpoint, Reducer, StateGraph


class Update(TypedDict, total=False):
    answer: str
    log: Annotated[list[str], Reducer(add, initial_factory=list)]


class State(Update):
    question: str


class Output(TypedDict):
    answer: str


def classify(state: State) -> Command[Literal["math", "chat"]]:
    route = "math" if state["question"].isdigit() else "chat"
    return Command(update={"log": [route]}, goto=route)


def math(state: State) -> Update:
    return {"answer": str(int(state["question"]) * 2)}


def chat(state: State) -> Update:
    return {"answer": "hello"}


builder = StateGraph(State, output_schema=Output)
builder.add_node("classify", classify)
builder.add_node("math", math)
builder.add_node("chat", chat)
builder.add_edge(Endpoint.start, "classify")
builder.add_edge("math", Endpoint.end)
builder.add_edge("chat", Endpoint.end)

graph = builder.compile()
result = graph.invoke({"question": "21"})
result["answer"]  # "42"
```

- `State` is the schema. Each key is a channel.
- `Update` is what a node returns. All keys optional.
- `Output` is what `invoke` returns.
- `Reducer` merges writes. No reducer means last write wins.
- `Command` writes and routes in one return.
- `Literal["math", "chat"]` names the routes. `compile` checks them.

## Types

`StateGraph(State, output_schema=Output)` is `StateGraph[State, State, Output]`.
`invoke` takes `State`. `invoke` returns `Output`.

Type checker finds these before run. Output from basedpyright.

| Mistake | Error |
|---|---|
| `goto="maths"` | `"Command[str]" is not assignable to "Command[Literal['math', 'chat']]"` |
| Node takes other state type | `No overloads for "add_node" match the provided arguments` |
| Wrong input key | `"questoin" is an undefined item in type "State"` |
| Wrong input value type | `"Literal[21]" is not assignable to "str"` |
| Key not in output | `"log" is not a defined key in "Output"` |
| Reducer initial of wrong type | `"Literal[0]" is not assignable to "list[str]"` |

Runtime finds the rest.

| Mistake | When | Error |
|---|---|---|
| Declared route not a node | `compile` | `ValueError: edges or declared targets refer to ['chat'], which are not nodes of this graph` |
| Node writes wrong value type | run | `ValueError: channel 'answer' cannot take the update 42` |

## More

- Checkpoints. `compile(checkpointer=...)`. Run stops. Run resumes.
- Wait for input. Node takes `Received[T]`. Send `Message(value=...)`.
- Dependencies. `Annotated[T, Depends(provider)]`.
- Fan out. `Send(node, arg)`.
- Join. `add_edge(("a", "b"), "c")`.
- Subgraphs. Pass a `StateGraph` to `add_node`.
- Stream. `stream` and `astream`.

## Develop

```bash
make check
uv run --group docs properdocs serve
```

## License

MIT
