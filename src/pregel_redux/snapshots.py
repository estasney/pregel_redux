from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from typing_extensions import TypeForm

from pregel_redux.checkpoints import CheckpointSource
from pregel_redux.configs import Namespace
from pregel_redux.messages import Entrance
from pregel_redux.task_refs import TaskRef


@dataclass(frozen=True)
class PendingTask:
    """The task did not finish yet."""


@dataclass(frozen=True)
class FinishedTask:
    """The task finished.

    Attributes:
        result: Keys and values the task wrote.
    """

    result: Mapping[str, object]


@dataclass(frozen=True)
class WaitingTask:
    """A node in the child graph of the task waits for a message.

    Attributes:
        accepts: Each node that waits and the type of value it accepts.
    """

    accepts: Mapping[Entrance, TypeForm[object]]


@dataclass(frozen=True)
class FailedTask:
    """The task raised an error.

    Attributes:
        error: Text of the error.
        accepts: Nodes in the child graph of the task that wait for a message.
    """

    error: str
    accepts: Mapping[Entrance, TypeForm[object]]


type TaskStatus = PendingTask | FinishedTask | WaitingTask | FailedTask


@dataclass(frozen=True)
class TaskSnapshot:
    """One task of a checkpoint. A task is one call of a node in one step.

    Attributes:
        id: ID of the task.
        path: What started the task. See `TaskRef`.
        status: The status of the task. See `TaskStatus`.
        state: Snapshot of the child graph if the node is a child graph.
    """

    id: str
    path: TaskRef
    status: TaskStatus
    state: "StateSnapshot | None"

    @property
    def name(self) -> str:
        return self.path.name


@dataclass(frozen=True)
class StateSnapshot:
    """The state of a thread at one checkpoint.

    `PersistentGraph.get_state` returns it.

    Attributes:
        values: The state values.
        checkpoint_ns: Path to the child graph. Empty for the top graph.
        checkpoint_id: ID of the checkpoint.
        parent_id: ID of the checkpoint before this one.
        created_at: Time the checkpoint was saved.
        step: Number of the step.
        source: What made the checkpoint.
        tasks: The tasks of the next step.
        accepts: Each node that waits and the type of value it accepts.
    """

    values: Mapping[str, object]
    checkpoint_ns: Namespace
    checkpoint_id: UUID
    parent_id: UUID | None
    created_at: datetime
    step: int
    source: CheckpointSource
    tasks: tuple[TaskSnapshot, ...]
    accepts: Mapping[Entrance, TypeForm[object]]

    @property
    def next(self) -> tuple[str, ...]:
        """Names of the nodes that run in the next step."""
        return tuple(task.name for task in self.tasks)
