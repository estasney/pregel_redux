import inspect
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Literal, get_args, get_origin

from pregel_redux.channels import extract_writes


class Endpoint(Enum):
    """Start and end of a graph.

    Use `Endpoint.start` as the source of an edge to mark the first nodes.
    Use `Endpoint.end` as a target to stop a branch.
    """

    start = "start"
    end = "end"


@dataclass(frozen=True)
class Send:
    """Run one node with a value that you give.

    Put `Send` objects in `Command.goto`. Each `Send` runs the node one time in the next step.
    The node gets `arg` as its first parameter and not the state.
    Use it to run one node for each item of a list.

    Attributes:
        node: Name of the node.
        arg: Value for the first parameter of the node. Its type is the `input_schema` of the node.
    """

    node: str
    arg: object


type Target[NameT: str] = NameT | Literal[Endpoint.end] | Send


@dataclass(frozen=True, kw_only=True)
class Command[NameT: str]:
    """Change the state and pick the next nodes in one return value.

    A node returns a `Command` in place of a state update.

    Write the names of the next nodes in the return type, for example `Command[Literal["a", "b"]]`.
    A type checker then rejects other names in `goto`.
    `compile` also checks that each name is a node of the graph.
    With `Command[str]` there is no check.

    You can also give a `Command` as the input of `PersistentGraph.invoke`.
    It then changes a saved thread before the run continues.

    Attributes:
        update: Keys and values to write. The same as the normal return value of a node.
        goto: Where to go next. Give a node name, `Endpoint.end` or a `Send`.
            A list of them is also valid.
            These nodes run in addition to the nodes that the edges pick.
    """

    update: object = None
    goto: Target[NameT] | Sequence[Target[NameT]] = ()


@dataclass(frozen=True)
class Routes:
    targets: frozenset[str]
    sends: tuple[Send, ...]


@dataclass(frozen=True)
class Outcome:
    writes: Mapping[str, object]
    routes: Routes


def resolve_goto(goto: object, node_names: Collection[str]) -> Routes:
    selections: Sequence[object]
    match goto:
        case str() | Endpoint() | Send():
            selections = [goto]
        case Sequence():
            selections = goto
        case _:
            raise TypeError(f"goto is {goto!r}, which is not a node name, Endpoint.end, a Send or a sequence of them")
    names: set[str] = set()
    sends: list[Send] = []
    for selection in selections:
        match selection:
            case Endpoint.end:
                continue
            case str():
                names.add(selection)
            case Send():
                sends.append(selection)
            case _:
                raise TypeError(f"goto contains {selection!r}, which is not a node name, Endpoint.end or a Send")
    unknown = sorted({*names, *(send.node for send in sends)} - set(node_names))
    if unknown:
        raise ValueError(f"goto refers to {unknown!r}, which are not nodes of this graph")
    return Routes(frozenset(names), tuple(sends))


def read_outcome(result: object, static_targets: frozenset[str], node_names: Collection[str]) -> Outcome:
    match result:
        case Command():
            routes = resolve_goto(result.goto, node_names)
            return Outcome(extract_writes(result.update), Routes(static_targets | routes.targets, routes.sends))
        case _:
            return Outcome(extract_writes(result), Routes(static_targets, ()))


def collect_literal_names(hint: object, *, inside_command: bool) -> frozenset[str]:
    origin = get_origin(hint)
    if origin is Literal:
        names = (argument for argument in get_args(hint) if isinstance(argument, str))
        return frozenset(names) if inside_command else frozenset()
    inside = inside_command or origin is Command
    return frozenset[str]().union(
        *(collect_literal_names(argument, inside_command=inside) for argument in get_args(hint))
    )


def read_declared_targets(function: Callable[..., object]) -> frozenset[str]:
    annotation = inspect.signature(function, eval_str=True).return_annotation
    return collect_literal_names(annotation, inside_command=False)
