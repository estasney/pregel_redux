from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum

from typing_extensions import TypeForm

from pregel_redux.messages import Entrance


@dataclass(frozen=True)
class Finished[OutputT]:
    """Run finished. Holds the output."""

    output: OutputT


@dataclass(frozen=True)
class Waiting:
    """Run waits for a message.

    Attributes:
        values: State at the stop.
        accepts: Type each waiting node accepts.
    """

    values: Mapping[str, object]
    accepts: Mapping[Entrance, TypeForm[object]]


class StopReason(Enum):
    """Cause of a stop."""

    breakpoint = "breakpoint"
    shutdown = "shutdown"


@dataclass(frozen=True)
class Stopped:
    """Run stopped at a breakpoint or a shutdown. Run again with input `None` to continue."""

    values: Mapping[str, object]
    reason: StopReason
