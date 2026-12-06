from dataclasses import dataclass, field

from pydantic import TypeAdapter
from typing_extensions import TypeForm

from pregel_redux.configs import Namespace


@dataclass(frozen=True)
class Entrance:
    """The address of a node that waits for a message.

    `Waiting.accepts` and `StateSnapshot.accepts` use it as keys.

    Attributes:
        checkpoint_ns: Path to the child graph of the node. Empty for the top graph.
        node: Name of the node.
    """

    checkpoint_ns: Namespace
    node: str


@dataclass(frozen=True)
class Message:
    """A value for a node that waits.

    A node waits when it has a parameter of type `Received[T]`.
    The run then stops with `Waiting`. Give a `Message` as the input of the next call to continue.

    Attributes:
        value: Value for the `Received` parameter. The graph parses it as type `T`.
        to: The node that gets the value. You can leave it empty if only one node waits.
    """

    value: object
    to: Entrance | None = None


@dataclass(frozen=True)
class MessageSchema:
    message_type: TypeForm[object]
    adapter: TypeAdapter[object] = field(compare=False, repr=False)
