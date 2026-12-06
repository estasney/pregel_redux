from operator import add
from typing import Annotated, TypedDict

from pregel_redux import Endpoint, Reducer, StateGraph


class State(TypedDict, total=False):
    parts: Annotated[list[str], Reducer(add, initial_factory=list)]
    summary: str


class Parts(TypedDict):
    parts: Annotated[list[str], Reducer(add, initial_factory=list)]


def fetch_a(state: State) -> State:
    return {"parts": ["a"]}


def fetch_b(state: State) -> State:
    return {"parts": ["b"]}


def summarize(state: Parts) -> State:
    return {"summary": "+".join(sorted(state["parts"]))}


builder = StateGraph(State)
builder.add_node("fetch_a", fetch_a)
builder.add_node("fetch_b", fetch_b)
builder.add_node("summarize", summarize, input_schema=Parts)
builder.add_edge(Endpoint.start, "fetch_a")
builder.add_edge(Endpoint.start, "fetch_b")
builder.add_edge(("fetch_a", "fetch_b"), "summarize")
builder.add_edge("summarize", Endpoint.end)

graph = builder.compile()
print(graph.invoke({}).get("summary"))
