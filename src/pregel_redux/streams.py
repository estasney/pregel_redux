from collections.abc import Callable, Mapping
from dataclasses import dataclass

from typing_extensions import TypeForm

from pregel_redux.configs import Namespace, Segment
from pregel_redux.messages import Entrance
from pregel_redux.results import StopReason
from pregel_redux.snapshots import StateSnapshot


@dataclass(frozen=True)
class ValuesPart:
    """Full state after a step."""

    values: Mapping[str, object]


@dataclass(frozen=True)
class UpdatesPart:
    """Values one node wrote."""

    node: str
    update: Mapping[str, object]


@dataclass(frozen=True)
class WaitingPart:
    """Run waits for a message."""

    accepts: Mapping[Entrance, TypeForm[object]]


@dataclass(frozen=True)
class StoppedPart:
    """Run stopped."""

    reason: StopReason


@dataclass(frozen=True)
class CustomPart:
    """Data a node sent with `StreamWriter`."""

    data: object


@dataclass(frozen=True)
class CheckpointPart:
    """Snapshot after a checkpoint."""

    state: StateSnapshot


@dataclass(frozen=True)
class TaskStartPart:
    """Task started."""

    id: str
    name: str
    input: object


@dataclass(frozen=True)
class TaskResultPart:
    """Task finished."""

    id: str
    name: str
    update: Mapping[str, object]


type StreamPart = (
    ValuesPart | UpdatesPart | WaitingPart | StoppedPart | CustomPart | CheckpointPart | TaskStartPart | TaskResultPart
)


@dataclass(frozen=True)
class ChildPart:
    """Part from a child graph, with its namespace."""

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
    """Send custom data to the stream. A node can request it as a parameter."""

    stream: Stream
    ns: Namespace

    def __call__(self, data: object) -> None:
        self.stream.send(self.ns, CustomPart(data))
