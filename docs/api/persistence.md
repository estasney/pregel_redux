# Persistence

::: pregel_redux.Checkpointer

::: pregel_redux.AsyncCheckpointer

::: pregel_redux.InMemoryCheckpointer
    options:
      members: false

::: pregel_redux.sqlite.SqliteCheckpointer
    options:
      members: [setup]

::: pregel_redux.Checkpoint
    options:
      members: false

::: pregel_redux.CheckpointTuple
    options:
      members: false

::: pregel_redux.CheckpointSource

::: pregel_redux.PendingWrite

## Snapshots

::: pregel_redux.StateSnapshot

::: pregel_redux.TaskSnapshot

::: pregel_redux.TaskStatus

::: pregel_redux.PendingTask

::: pregel_redux.FinishedTask

::: pregel_redux.WaitingTask

::: pregel_redux.FailedTask

::: pregel_redux.TaskRef

::: pregel_redux.StartRef

::: pregel_redux.PullRef

::: pregel_redux.PushRef

::: pregel_redux.Namespace

::: pregel_redux.Segment
