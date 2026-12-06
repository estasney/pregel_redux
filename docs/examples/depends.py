from collections.abc import Iterator
from typing import Annotated, TypedDict

from pregel_redux import Depends, Endpoint, Scope, StateGraph


class State(TypedDict, total=False):
    answer: str


class Client:
    def ask(self) -> str:
        return "42"

    def close(self) -> None:
        print("closed")


def open_client() -> Iterator[Client]:
    client = Client()
    yield client
    client.close()


type ClientDep = Annotated[Client, Depends(open_client, scope=Scope.run)]


def answer(state: State, client: ClientDep) -> State:
    return {"answer": client.ask()}


class FakeClient(Client):
    def ask(self) -> str:
        return "fake"


builder = StateGraph(State)
builder.add_node("answer", answer)
builder.add_edge(Endpoint.start, "answer")
builder.add_edge("answer", Endpoint.end)

print(builder.compile().invoke({}))
print(builder.compile({open_client: FakeClient}).invoke({}))
