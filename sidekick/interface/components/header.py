"""Widget title bar and window controls."""

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QWidget

from sidekick.execution.task_state import TaskState


class Header(QWidget):
    """Compact title bar with status and native window actions."""

    settings_clicked = Signal()
    minimize_clicked = Signal()
    close_clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._drag_offset: QPoint | None = None
        self.setObjectName("header")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)

        mascot = QLabel("S")
        mascot.setObjectName("mascot")
        mascot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mascot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        title = QLabel("Sidekick")
        title.setObjectName("appTitle")
        title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        demo_badge = QLabel("DEMO")
        demo_badge.setObjectName("demoBadge")
        demo_badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._status_dot = QLabel()
        self._status_dot.setObjectName("statusDot")
        self._status_text = QLabel(TaskState.IDLE.value)
        self._status_text.setObjectName("headerStatus")
        for label in (self._status_dot, self._status_text):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(mascot)
        layout.addWidget(title)
        layout.addWidget(demo_badge)
        layout.addStretch(1)
        layout.addWidget(self._status_dot)
        layout.addWidget(self._status_text)
        layout.addSpacing(6)

        self.settings_button = self._button("...", "Settings", "settingsButton")
        self.minimize_button = self._button("-", "Minimize", "minimizeButton")
        self.close_button = self._button("x", "Close", "closeButton")
        layout.addWidget(self.settings_button)
        layout.addWidget(self.minimize_button)
        layout.addWidget(self.close_button)

        self.settings_button.clicked.connect(self.settings_clicked)
        self.minimize_button.clicked.connect(self.minimize_clicked)
        self.close_button.clicked.connect(self.close_clicked)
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
        """Update the title-bar status text and its color."""
        if cancellation_requested:
            text = "Cancelling..."
            color = "#e7a94b"
        else:
            text = state.value
            color = {
                TaskState.IDLE: "#8692a7",
                TaskState.RUNNING: "#65a9ff",
                TaskState.PAUSED: "#e7a94b",
                TaskState.ABORTED: "#e78b65",
                TaskState.COMPLETED: "#61c995",
                TaskState.FAILED: "#ef7078",
            }[state]
        self._status_text.setText(text)
        self._status_dot.setStyleSheet(
            f"background-color: {color}; border-radius: 4px;"
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = (
                event.globalPosition().toPoint()
                - self.window().frameGeometry().topLeft()
            )
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (
            self._drag_offset is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            self.window().move(
                event.globalPosition().toPoint() - self._drag_offset
            )
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)
