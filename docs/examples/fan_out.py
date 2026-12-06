from operator import add
from typing import Annotated, TypedDict

from pregel_redux import Command, Endpoint, Reducer, Send, StateGraph


class Update(TypedDict, total=False):
    jokes: Annotated[list[str], Reducer(add, initial_factory=list)]


class State(Update):
    topics: list[str]


class Topic(TypedDict):
    topic: str


def plan(state: State) -> Command[str]:
    return Command(goto=[Send("write", {"topic": topic}) for topic in state["topics"]])


def write(request: Topic) -> Update:
    return {"jokes": [f"joke about {request['topic']}"]}


builder = StateGraph(State)
builder.add_node("plan", plan)
builder.add_node("write", write, input_schema=Topic)
builder.add_edge(Endpoint.start, "plan")
builder.add_edge("write", Endpoint.end)

graph = builder.compile()
print(graph.invoke({"topics": ["cats", "dogs"]}).get("jokes"))
