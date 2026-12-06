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
print(result["answer"])
