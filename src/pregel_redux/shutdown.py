import asyncio
import signal
import time
from collections.abc import Callable, Collection, Coroutine, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from types import FrameType
from typing import Protocol, assert_never


class RunAborted(Exception):
    """The shutdown signal stopped the run in the middle of a step.

    The tasks of that step did not finish. The last checkpoint holds the state before the step.
    """


@dataclass(frozen=True)
class NotRequested:
    pass


@dataclass(frozen=True)
class Graceful:
    deadline: float | None


@dataclass(frozen=True)
class Aborted:
    pass


type ShutdownState = NotRequested | Graceful | Aborted


class ShutdownSignal(Protocol):
    """Tells a run to stop.

    Give it to `PersistentGraph.invoke` as `signal`. The run checks it between steps.
    After a shutdown request the run stops with `Stopped` at the end of the current step.
    After an abort the run cancels its tasks and raises `RunAborted`.

    A node of a `PersistentGraph` gets it when it has a parameter of this type.
    Use it in a long node to stop early.
    """

    @property
    def requested(self) -> bool: ...

    @property
    def aborted(self) -> bool: ...

    def seconds_until_abort(self) -> float | None: ...

    def subscribe(self, listener: Callable[[], object]) -> Callable[[], None]: ...


@dataclass(eq=False)
class ShutdownController:
    """Make a shutdown signal and send stop requests to it.

    Use it when you control the stop yourself, for example in a server.
    Use `graceful_shutdown` to connect it to OS signals.
    """

    clock: Callable[[], float] = time.monotonic
    state: ShutdownState = field(default_factory=NotRequested, init=False)
    listeners: list[Callable[[], object]] = field(default_factory=list, init=False)

    @property
    def signal(self) -> ShutdownSignal:
        return self

    @property
    def requested(self) -> bool:
        match self.state:
            case NotRequested():
                return False
            case Graceful() | Aborted():
                return True
            case _:
                assert_never(self.state)

    @property
    def aborted(self) -> bool:
        remaining = self.seconds_until_abort()
        return remaining is not None and remaining <= 0

    def seconds_until_abort(self) -> float | None:
        match self.state:
            case NotRequested():
                return None
            case Graceful(deadline=deadline):
                return None if deadline is None else max(0.0, deadline - self.clock())
            case Aborted():
                return 0.0
            case _:
                assert_never(self.state)

    def subscribe(self, listener: Callable[[], object]) -> Callable[[], None]:
        listeners = self.listeners
        listeners.append(listener)

        def unsubscribe() -> None:
            if listener in listeners:
                listeners.remove(listener)

        return unsubscribe

    def shutdown(self, grace_period: float | None = None) -> None:
        """Ask the run to stop after the current step.

        Args:
            grace_period: Seconds to wait for the step to finish. After that time the run aborts.
                If you give none the run waits until the step finishes.
        """
        deadline = None if grace_period is None else self.clock() + grace_period
        match self.state:
            case NotRequested():
                self.enter(Graceful(deadline))
            case Graceful(deadline=earlier):
                deadlines = [each for each in (earlier, deadline) if each is not None]
                self.enter(Graceful(min(deadlines, default=None)))
            case Aborted():
                self.enter(self.state)
            case _:
                assert_never(self.state)

    def abort(self) -> None:
        """Stop the run now. The running tasks are cancelled."""
        self.enter(Aborted())

    def enter(self, state: ShutdownState) -> None:
        self.state = state
        for listener in list(self.listeners):
            listener()


async def run_until_abort[ResultT](shutdown: ShutdownSignal, work: Coroutine[object, object, ResultT]) -> ResultT:
    if shutdown.aborted:
        work.close()
        raise RunAborted("the shutdown signal of the run is aborted")
    loop = asyncio.get_running_loop()
    task = asyncio.ensure_future(work)
    timers: list[asyncio.TimerHandle] = []
    aborting = False

    def abort() -> None:
        nonlocal aborting
        if not aborting:
            aborting = True
            task.cancel()

    def react() -> None:
        remaining = shutdown.seconds_until_abort()
        if remaining is None:
            return
        if remaining <= 0:
            abort()
        else:
            timers.append(loop.call_later(remaining, abort))

    unsubscribe = shutdown.subscribe(lambda: loop.call_soon_threadsafe(react))
    react()
    try:
        return await task
    except asyncio.CancelledError:
        current = asyncio.current_task()
        if not aborting or (current is not None and current.cancelling()):
            raise
        raise RunAborted("the run was aborted by its shutdown signal") from None
    finally:
        unsubscribe()
        for timer in timers:
            timer.cancel()


@contextmanager
def graceful_shutdown(
    *,
    grace_period: float | None = None,
    signals: Collection[signal.Signals] = (signal.SIGINT, signal.SIGTERM),
) -> Generator[ShutdownSignal]:
    """Connect `SIGINT` and `SIGTERM` to a shutdown signal.

    The first signal asks the run to stop after the current step.
    The second signal aborts the run.
    When the `with` block ends the old signal handlers come back.

    Args:
        grace_period: Seconds to wait after the first signal. After that time the run aborts.
        signals: The OS signals to handle.
    """
    controller = ShutdownController()

    def handle(number: int, frame: FrameType | None) -> None:
        if controller.signal.requested:
            controller.abort()
        else:
            controller.shutdown(grace_period)

    earlier: dict[signal.Signals, Callable[[int, FrameType | None], object] | int | None] = {}
    try:
        for number in signals:
            earlier[number] = signal.signal(number, handle)
        yield controller.signal
    finally:
        for number, handler in earlier.items():
            signal.signal(number, handler)
