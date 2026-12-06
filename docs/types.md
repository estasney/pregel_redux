# Types

A graph has three types. State, input and output.

```python
builder = StateGraph(State, output_schema=Output)  # StateGraph[State, State, Output]
graph = builder.compile()  # CompiledGraph[State, State, Output]
result = graph.invoke({"question": "21"})  # Output
```

## Type checker

The examples use the graph from [Quickstart](quickstart.md). Output is from basedpyright.

| Mistake | Error |
|---|---|
| `goto="maths"` | `"Command[str]" is not assignable to "Command[Literal['math', 'chat']]"` |
| Node takes other state type | `No overloads for "add_node" match the provided arguments` |
| Wrong input key | `"questoin" is an undefined item in type "State"` |
| Wrong input value type | `"Literal[21]" is not assignable to "str"` |
| Key not in output | `"log" is not a defined key in "Output"` |
| Reducer initial of wrong type | `"Literal[0]" is not assignable to "list[str]"` |

## Runtime

Pydantic parses each input and each write. `compile` reads the `Literal` in `Command`.

| Mistake | When | Error |
|---|---|---|
| Declared route not a node | `compile` | `ValueError: edges or declared targets refer to ['chat'], which are not nodes of this graph` |
| Node writes wrong value type | run | `ValueError: channel 'answer' cannot take the update 42` |
| Two writes to a key without reducer | run | `ValueError` |
| `Received` node without checkpointer | `compile` | `ValueError` |

## Rules

- Declare routes with `Command[Literal[...]]`. `Command[str]` turns off the check.
- Give `output_schema` when callers need fewer keys than the state has.
- Give a node `input_schema` when it reads fewer keys. See [Join](guide/flow.md#join).
