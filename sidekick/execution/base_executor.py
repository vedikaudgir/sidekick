"""Execution backend interface and cooperative task control."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
import threading
import time


class TaskAborted(Exception):
    """Raised when a worker observes a cooperative cancellation request."""


class ExecutionControl:
    """Thread-safe pause, resume, and cancellation coordination."""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._paused = False
        self._aborted = False

    def pause(self) -> None:
        """Pause execution at the next cooperative wait point."""
        with self._condition:
            self._paused = True
            self._condition.notify_all()

    def resume(self) -> None:
        """Resume a paused execution."""
        with self._condition:
            self._paused = False
            self._condition.notify_all()

    def abort(self) -> None:
        """Request cancellation and wake any waiting worker."""
        with self._condition:
            self._aborted = True
            self._condition.notify_all()

    def checkpoint(self) -> None:
        """Wait while paused and raise if the task was cancelled."""
        with self._condition:
            while self._paused and not self._aborted:
                self._condition.wait()
            if self._aborted:
                raise TaskAborted

    def wait(self, duration: float) -> None:
        """Wait for active execution time, excluding time spent paused."""
        remaining = max(0.0, duration)
        while remaining > 0:
            with self._condition:
                while self._paused and not self._aborted:
                    self._condition.wait()
                if self._aborted:
                    raise TaskAborted

                started = time.monotonic()
                self._condition.wait(timeout=remaining)
                remaining -= time.monotonic() - started

        self.checkpoint()


class BaseExecutor(ABC):
    """Interface implemented by demo and future execution backends."""

    @abstractmethod
    def create_steps(self, command: str) -> Sequence[str]:
        """Return the steps required to process a submitted command."""

    @abstractmethod
    def execute_step(self, step: str, control: ExecutionControl) -> None:
        """Execute one step while honoring pause and cancellation requests."""
