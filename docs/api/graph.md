# Graph

::: pregel_redux.StateGraph
    options:
      members: [__init__, add_node, add_edge, compile]

::: pregel_redux.CompiledGraph
    options:
      members: [invoke, ainvoke, stream, astream]

::: pregel_redux.PersistentGraph
    options:
      members: [invoke, ainvoke, stream, astream, get_state, aget_state, get_state_history, aget_state_history, update_state, aupdate_state]

::: pregel_redux.Command

::: pregel_redux.Send

::: pregel_redux.Endpoint
