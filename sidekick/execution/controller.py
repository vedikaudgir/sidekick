"""Qt task lifecycle controller."""

from PySide6.QtCore import QObject, QThread, Qt, Signal

from sidekick.execution.base_executor import (
    BaseExecutor,
    ExecutionControl,
)
from sidekick.execution.task_state import TaskState
from sidekick.execution.worker import TaskWorker


class TaskController(QObject):
    """Own task state and coordinate a worker running an executor."""

    state_changed = Signal(object)
    task_changed = Signal(str)
    step_changed = Signal(str)
    progress_changed = Signal(int)
    log_message = Signal(str)
    error_occurred = Signal(str)
    can_start_changed = Signal(bool)
    cancellation_requested_changed = Signal(bool)

    _ACTIVE_STATES = {TaskState.RUNNING, TaskState.PAUSED}

    def __init__(self, executor: BaseExecutor, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._executor = executor
        self._state = TaskState.IDLE
        self._thread: QThread | None = None
        self._worker: TaskWorker | None = None
        self._control: ExecutionControl | None = None
        self._worker_outcome: tuple[TaskState, str] | None = None
        self._cancellation_requested = False
        self.task_description = ""
        self.current_step = ""
        self.progress = 0

    @property
    def state(self) -> TaskState:
        """Return the current task lifecycle state."""
        return self._state

    @property
    def can_start(self) -> bool:
        """Whether a new worker can be started immediately."""
        return self._state not in self._ACTIVE_STATES and self._thread is None

    @property
    def worker_running(self) -> bool:
        """Whether the background QThread is still running."""
        return self._thread is not None and self._thread.isRunning()

    @property
    def cancellation_requested(self) -> bool:
        """Whether cancellation has been requested for the active task."""
        return self._cancellation_requested

    def start_task(self, command: str) -> None:
        """Start a new task using the configured execution backend."""
        if not command.strip():
            raise ValueError("Enter a command before starting a task.")
        if self._state in self._ACTIVE_STATES:
            raise RuntimeError("A task is already active.")
        if self._thread is not None:
            raise RuntimeError("The previous task worker is still shutting down.")

        self.task_description = command.strip()
        self.current_step = "Preparing demo execution"
        self.progress = 0
        self._worker_outcome = None
        self._cancellation_requested = False
        self.task_changed.emit(self.task_description)
        self.step_changed.emit(self.current_step)
        self.progress_changed.emit(self.progress)

        control = ExecutionControl()
        thread = QThread(self)
        worker = TaskWorker(self.task_description, self._executor, control)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.step_changed.connect(self._update_step)
        worker.progress_changed.connect(self._update_progress)
        worker.log_message.connect(self.log_message)
        worker.finished.connect(self._store_worker_outcome)
        worker.finished.connect(thread.quit, Qt.ConnectionType.DirectConnection)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(self._on_thread_finished)
        thread.finished.connect(thread.deleteLater)

        self._control = control
        self._thread = thread
        self._worker = worker
        self._set_state(TaskState.RUNNING)
        self.can_start_changed.emit(self.can_start)
        self.cancellation_requested_changed.emit(False)
        thread.start()

    def pause_task(self) -> None:
        """Pause the running task at the next backend checkpoint."""
        self._require_active(TaskState.RUNNING)
        if self._cancellation_requested:
            raise RuntimeError("Cannot pause while cancellation is pending.")
        if self._control is None:
            raise RuntimeError("The task worker is unavailable.")
        self._control.pause()
        self._set_state(TaskState.PAUSED)
        self.log_message.emit("Task paused.")

    def resume_task(self) -> None:
        """Resume the existing paused task."""
        self._require_active(TaskState.PAUSED)
        if self._cancellation_requested:
            raise RuntimeError("Cannot resume while cancellation is pending.")
        if self._control is None:
            raise RuntimeError("The task worker is unavailable.")
        self._control.resume()
        self._set_state(TaskState.RUNNING)
        self.log_message.emit("Task resumed.")

    def abort_task(self) -> None:
        """Request cooperative cancellation of the current task."""
        if self._state not in self._ACTIVE_STATES:
            raise RuntimeError("There is no active task to abort.")
        if self._cancellation_requested:
            raise RuntimeError("Task cancellation is already pending.")
        if self._control is None:
            raise RuntimeError("The task worker is unavailable.")
        self._cancellation_requested = True
        self._control.abort()
        self.cancellation_requested_changed.emit(True)
        self.log_message.emit("Abort requested; waiting for the worker to stop.")

    def shutdown(self, timeout_ms: int = 5000) -> bool:
        """Cancel active work and wait briefly for the worker to stop."""
        if self._control is not None:
            self._control.abort()
        thread = self._thread
        if thread is not None and thread.isRunning():
            if not thread.wait(timeout_ms):
                message = "Task worker did not stop before the shutdown timeout."
                self.error_occurred.emit(message)
                self.log_message.emit(f"ERROR: {message}")
                return False
        return True

    def _require_active(self, expected: TaskState) -> None:
        if self._state is not expected:
            raise RuntimeError(
                f"Cannot perform this operation while task state is "
                f"{self._state.value}."
            )

    def _set_state(self, state: TaskState) -> None:
        allowed_transitions = {
            TaskState.IDLE: {TaskState.RUNNING},
            TaskState.RUNNING: {
                TaskState.PAUSED,
                TaskState.ABORTED,
                TaskState.COMPLETED,
                TaskState.FAILED,
            },
            TaskState.PAUSED: {
                TaskState.RUNNING,
                TaskState.ABORTED,
                TaskState.FAILED,
            },
            TaskState.ABORTED: {TaskState.RUNNING},
            TaskState.COMPLETED: {TaskState.RUNNING},
            TaskState.FAILED: {TaskState.RUNNING},
        }
        if state not in allowed_transitions[self._state]:
            raise RuntimeError(
                f"Invalid task state transition: {self._state.value} "
                f"to {state.value}."
            )
        self._state = state
        self.state_changed.emit(state)

    def _update_step(self, step: str) -> None:
        self.current_step = step
        self.step_changed.emit(step)

    def _update_progress(self, progress: int) -> None:
        self.progress = progress
        self.progress_changed.emit(progress)

    def _store_worker_outcome(self, state: TaskState, error: str) -> None:
        self._worker_outcome = (state, error)

    def _on_thread_finished(self) -> None:
        thread = self._thread
        if thread is not None:
            thread.wait()
        self._thread = None
        self._worker = None
        self._control = None
        self._cancellation_requested = False
        self.cancellation_requested_changed.emit(False)

        outcome = self._worker_outcome
        self._worker_outcome = None
        if outcome is None:
            outcome = (
                TaskState.FAILED,
                "Execution worker stopped without reporting an outcome.",
            )

        state, error = outcome
        if error:
            self.error_occurred.emit(error)
        if state in {TaskState.ABORTED, TaskState.COMPLETED, TaskState.FAILED}:
            self._set_state(state)
        self.can_start_changed.emit(self.can_start)
