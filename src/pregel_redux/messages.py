from dataclasses import dataclass, field

from pydantic import TypeAdapter
from typing_extensions import TypeForm

from pregel_redux.configs import Namespace


@dataclass(frozen=True)
class Entrance:
    """Node that waits for a message, and its namespace."""

    checkpoint_ns: Namespace
    node: str


@dataclass(frozen=True)
class Message:
    """Value for a node that waits. Pass it as the input of a run.

    Args:
        value: Value for the `Received` parameter.
        to: Node to send to. `None` works when one node waits only.
    """

    value: object
    to: Entrance | None = None


@dataclass(frozen=True)
class MessageSchema:
    message_type: TypeForm[object]
    adapter: TypeAdapter[object] = field(compare=False, repr=False)
