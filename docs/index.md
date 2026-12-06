# pregel_redux

Graph runs. Nodes write state. Types checked.

- LangGraph-style API.
- Typed end to end. Python 3.12+.
- Checkpoints, messages, dependencies, streams.

## Install

```bash
uv add pregel-redux
uv add 'pregel-redux[sqlite]'
```

The `sqlite` extra adds `SqliteCheckpointer`.

## Pages

- [Quickstart](quickstart.md). One graph from start to end.
- [Types](types.md). Errors the type checker finds.
- [Guide](guide/state.md). One page for each feature.
- [API](api/graph.md). Made from the docstrings.
- [Style](style.md). Rules for these docs.
