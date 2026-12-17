"""Sidebar header with task and visibility controls."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QWidget

from sidekick.execution.task_state import TaskState


class Header(QWidget):
    """Compact identity and action bar for the assistant panel."""

    settings_clicked = Signal()
    new_task_clicked = Signal()
    hide_clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("header")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        mascot = QLabel("S")
        mascot.setObjectName("mascot")
        mascot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("Sidekick")
        title.setObjectName("appTitle")
        demo_badge = QLabel("DEMO")
        demo_badge.setObjectName("demoBadge")

        self._status_dot = QLabel()
        self._status_dot.setObjectName("statusDot")
        self._status_text = QLabel(TaskState.IDLE.value)
        self._status_text.setObjectName("headerStatus")

        layout.addWidget(mascot)
        layout.addWidget(title)
        layout.addWidget(demo_badge)
        layout.addStretch(1)
        layout.addWidget(self._status_dot)
        layout.addWidget(self._status_text)

        self.new_task_button = self._button("+", "New task", "newTaskButton")
        self.settings_button = self._button("...", "Settings", "settingsButton")
        self.hide_button = self._button("›", "Hide panel", "hideButton")
        layout.addWidget(self.new_task_button)
        layout.addWidget(self.settings_button)
        layout.addWidget(self.hide_button)

        self.new_task_button.clicked.connect(self.new_task_clicked)
        self.settings_button.clicked.connect(self.settings_clicked)
        self.hide_button.clicked.connect(self.hide_clicked)
        self.set_status(TaskState.IDLE)

    @staticmethod
    def _button(text: str, tooltip: str, name: str) -> QToolButton:
        button = QToolButton()
        button.setText(text)
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        button.setObjectName(name)
        return button

    def set_status(
        self,
        state: TaskState,
        cancellation_requested: bool = False,
    ) -> None:
        """Update the status label and its neutral state color."""
        if cancellation_requested:
            text = "Cancelling..."
            color = "#c8a978"
        else:
            text = state.value
            color = {
                TaskState.IDLE: "#858c96",
                TaskState.RUNNING: "#aeb8c4",
                TaskState.PAUSED: "#c8a978",
                TaskState.ABORTED: "#c98c82",
                TaskState.COMPLETED: "#8eae99",
                TaskState.FAILED: "#d68d8d",
            }[state]
        self._status_text.setText(text)
        self._status_dot.setStyleSheet(
            f"background-color: {color}; border-radius: 4px;"
        )
