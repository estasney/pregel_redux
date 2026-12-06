from typing import TypedDict

from pregel_redux import CustomPart, Endpoint, StateGraph, StreamWriter, UpdatesPart


class State(TypedDict, total=False):
    answer: str


def answer(state: State, writer: StreamWriter) -> State:
    writer("thinking")
    return {"answer": "42"}


builder = StateGraph(State)
builder.add_node("answer", answer)
builder.add_edge(Endpoint.start, "answer")
builder.add_edge("answer", Endpoint.end)

for part in builder.compile().stream({}):
    match part:
        case CustomPart(data=data):
            print("custom", data)
        case UpdatesPart(node=node, update=update):
            print("update", node, update)
        case _:
            pass
