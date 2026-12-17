"""Background worker for running execution backends."""

from collections.abc import Sequence

from PySide6.QtCore import QObject, Signal, Slot

from sidekick.execution.base_executor import (
    BaseExecutor,
    ExecutionControl,
    TaskAborted,
)
from sidekick.execution.task_state import TaskState


class TaskWorker(QObject):
    """Run a backend away from the interface thread and report progress."""

    step_changed = Signal(str)
    progress_changed = Signal(int)
    log_message = Signal(str)
    finished = Signal(object, str)

    def __init__(
        self,
        command: str,
        executor: BaseExecutor,
        control: ExecutionControl,
    ) -> None:
        super().__init__()
        self._command = command
        self._executor = executor
        self._control = control

    @Slot()
    def run(self) -> None:
        """Execute the task and always report a terminal outcome."""
        outcome = TaskState.COMPLETED
        error_message = ""

        try:
            steps: Sequence[str] = self._executor.create_steps(self._command)
            if not steps:
                raise ValueError("The execution backend returned no task steps.")

            self.log_message.emit(
                "DEMO MODE: no computer operations will be performed."
            )
            for index, step in enumerate(steps, start=1):
                self._control.checkpoint()
                self.step_changed.emit(step)
                self.log_message.emit(f"DEMO: Starting step {index}/{len(steps)}.")
                self._executor.execute_step(step, self._control)
                self._control.checkpoint()
                progress = round(index * 100 / len(steps))
                self.progress_changed.emit(progress)
                self.log_message.emit(f"DEMO: Finished step {index}/{len(steps)}.")
        except TaskAborted:
            outcome = TaskState.ABORTED
            self.log_message.emit("DEMO: Task cancelled cooperatively.")
        except Exception as error:
            outcome = TaskState.FAILED
            error_message = f"{type(error).__name__}: {error}"
            self.log_message.emit(f"ERROR: {error_message}")
        else:
            self.log_message.emit("DEMO: Task completed successfully.")
        finally:
            self.finished.emit(outcome, error_message)
