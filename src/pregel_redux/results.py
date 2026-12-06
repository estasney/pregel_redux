from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum

from typing_extensions import TypeForm

from pregel_redux.messages import Entrance


@dataclass(frozen=True)
class Finished[OutputT]:
    """The run reached the end.

    Attributes:
        output: The result. Its type is the output type of the graph.
    """

    output: OutputT


@dataclass(frozen=True)
class Waiting:
    """The run stopped because a node waits for a message.

    Send the value with `Message` as the input of the next call.

    Attributes:
        values: The state when the run stopped.
        accepts: Each node that waits and the type of value it accepts.
    """

    values: Mapping[str, object]
    accepts: Mapping[Entrance, TypeForm[object]]


class StopReason(Enum):
    """Why a run stopped before the end.

    - `breakpoint`: The run reached a node in `interrupt_before` or `interrupt_after`.
    - `shutdown`: A shutdown signal asked the run to stop.
    """

    breakpoint = "breakpoint"
    shutdown = "shutdown"


@dataclass(frozen=True)
class Stopped:
    """The run stopped before the end.

    Call the graph again with input `None` and the same thread ID to continue.

    Attributes:
        values: The state when the run stopped.
        reason: Why the run stopped.
    """

    values: Mapping[str, object]
    reason: StopReason
