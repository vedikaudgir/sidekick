"""Task progress and execution log display."""

from PySide6.QtWidgets import (
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from sidekick.execution.task_state import TaskState


class ExecutionMonitor(QWidget):
    """Show current task details, progress, state, and execution logs."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        heading = QLabel("Execution monitor")
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)

        self.task_label = QLabel("No task submitted yet")
        self.task_label.setObjectName("taskDescription")
        self.task_label.setWordWrap(True)
        layout.addWidget(self.task_label)

        self.step_label = QLabel("Waiting for a command")
        self.step_label.setObjectName("currentStep")
        self.step_label.setWordWrap(True)
        layout.addWidget(self.step_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("taskProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%p%")
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel(TaskState.IDLE.value)
        self.status_label.setObjectName("monitorStatus")
        layout.addWidget(self.status_label)

        self.error_label = QLabel()
        self.error_label.setObjectName("errorMessage")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("executionLog")
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(250)
        self.log_view.setPlaceholderText(
            "DEMO MODE: execution messages will appear here."
        )
        self.log_view.setMinimumHeight(115)
        layout.addWidget(self.log_view, 1)

    def set_task(self, description: str) -> None:
        """Display the submitted task description and clear an old error."""
        self.task_label.setText(description)
        self.error_label.clear()
        self.error_label.hide()

    def set_step(self, step: str) -> None:
        """Display the current execution step."""
        self.step_label.setText(f"Current step: {step}")

    def set_progress(self, progress: int) -> None:
        """Display progress as a percentage."""
        self.progress_bar.setValue(progress)

    def set_state(self, state: TaskState) -> None:
        """Display the current task state."""
        self.status_label.setText(f"Status: {state.value}")

    def append_log(self, message: str) -> None:
        """Append a log message and scroll to the latest entry."""
        self.log_view.appendPlainText(message)

    def show_error(self, message: str) -> None:
        """Display an execution error prominently."""
        self.error_label.setText(message)
        self.error_label.show()
