"""Task lifecycle control buttons."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from sidekick.execution.task_state import TaskState


class TaskControls(QWidget):
    """Show only the task controls relevant to the current state."""

    run_requested = Signal()
    pause_requested = Signal()
    resume_requested = Signal()
    abort_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.run_button = self._button("Run task", "runButton")
        self.pause_button = self._button("Pause", "pauseButton")
        self.resume_button = self._button("Resume", "resumeButton")
        self.abort_button = self._button("Abort", "abortButton")
        self.run_button.setObjectName("primaryButton")
        self.abort_button.setObjectName("dangerButton")

        for button in (
            self.run_button,
            self.pause_button,
            self.resume_button,
            self.abort_button,
        ):
            layout.addWidget(button)

        self.run_button.clicked.connect(self.run_requested)
        self.pause_button.clicked.connect(self.pause_requested)
        self.resume_button.clicked.connect(self.resume_requested)
        self.abort_button.clicked.connect(self.abort_requested)
        self._cancelling = False
        self.set_state(TaskState.IDLE, can_start=True, has_command=False)

    @staticmethod
    def _button(text: str, name: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(name)
        return button

    def set_cancelling(self, cancelling: bool) -> None:
        """Disable actions while cooperative cancellation is completing."""
        self._cancelling = cancelling

    def set_state(
        self,
        state: TaskState,
        can_start: bool,
        has_command: bool,
    ) -> None:
        """Update button visibility and enabled state."""
        active = state in {TaskState.RUNNING, TaskState.PAUSED}
        self.run_button.setVisible(not active)
        self.run_button.setEnabled(can_start and has_command)
        self.pause_button.setVisible(state is TaskState.RUNNING)
        self.pause_button.setEnabled(
            state is TaskState.RUNNING and not self._cancelling
        )
        self.resume_button.setVisible(state is TaskState.PAUSED)
        self.resume_button.setEnabled(
            state is TaskState.PAUSED and not self._cancelling
        )
        self.abort_button.setVisible(active)
        self.abort_button.setEnabled(active and not self._cancelling)
