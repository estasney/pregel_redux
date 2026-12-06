from typing import TypedDict

from pregel_redux import Endpoint, Finished, InMemoryCheckpointer, Message, Received, StateGraph, Waiting


class State(TypedDict, total=False):
    draft: str
    approved: bool


def write(state: State) -> State:
    return {"draft": "v1"}


def review(state: State, approved: Received[bool]) -> State:
    return {"approved": approved}


builder = StateGraph(State)
builder.add_node("write", write)
builder.add_node("review", review)
builder.add_edge(Endpoint.start, "write")
builder.add_edge("write", "review")
builder.add_edge("review", Endpoint.end)
graph = builder.compile(checkpointer=InMemoryCheckpointer())

match graph.invoke({}, "thread-1"):
    case Waiting(values=values):
        print("waiting", values)
    case other:
        raise RuntimeError(other)

match graph.invoke(Message(value=True), "thread-1"):
    case Finished(output=output):
        print("finished", output)
    case other:
        raise RuntimeError(other)
