from collections.abc import Callable, Mapping
from dataclasses import dataclass

from typing_extensions import TypeForm

from pregel_redux.configs import Namespace, Segment
from pregel_redux.messages import Entrance
from pregel_redux.results import StopReason
from pregel_redux.snapshots import StateSnapshot


@dataclass(frozen=True)
class ValuesPart:
    """The full state at the end of a step."""

    values: Mapping[str, object]


@dataclass(frozen=True)
class UpdatesPart:
    """The keys and values one node wrote."""

    node: str
    update: Mapping[str, object]


@dataclass(frozen=True)
class WaitingPart:
    """The run stopped because a node waits for a message."""

    accepts: Mapping[Entrance, TypeForm[object]]


@dataclass(frozen=True)
class StoppedPart:
    """The run stopped before the end."""

    reason: StopReason


@dataclass(frozen=True)
class CustomPart:
    """Data that a node sent with its `StreamWriter`."""

    data: object


@dataclass(frozen=True)
class CheckpointPart:
    """The graph saved a checkpoint."""

    state: StateSnapshot


@dataclass(frozen=True)
class TaskStartPart:
    """A task started. A task is one call of a node in one step."""

    id: str
    name: str
    input: object


@dataclass(frozen=True)
class TaskResultPart:
    """A task finished. The part holds what the task wrote."""

    id: str
    name: str
    update: Mapping[str, object]


type StreamPart = (
    ValuesPart | UpdatesPart | WaitingPart | StoppedPart | CustomPart | CheckpointPart | TaskStartPart | TaskResultPart
)


@dataclass(frozen=True)
class ChildPart:
    """A part from a child graph.

    Attributes:
        ns: Path to the child graph.
        part: The part from the child graph.
    """

    ns: tuple[Segment, *tuple[Segment, ...]]
    part: StreamPart


@dataclass(frozen=True)
class Stream:
    emit: Callable[[StreamPart | ChildPart], None]

    def send(self, ns: Namespace, part: StreamPart) -> None:
        match ns:
            case ():
                self.emit(part)
            case (first, *rest):
                self.emit(ChildPart((first, *rest), part))
            case _:
                raise TypeError(f"the namespace {ns!r} is not a tuple")


@dataclass(frozen=True)
class StreamWriter:
    """Send your own data to the stream.

    A node gets it when it has a parameter of this type.
    Call it with any value. The stream yields the value as a `CustomPart`.
    """

    stream: Stream
    ns: Namespace

    def __call__(self, data: object) -> None:
        self.stream.send(self.ns, CustomPart(data))
