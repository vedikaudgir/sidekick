"""Main floating Sidekick desktop widget."""

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QCloseEvent
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QMenu,
    QVBoxLayout,
    QWidget,
)

from sidekick.execution.controller import TaskController
from sidekick.execution.task_state import TaskState
from sidekick.interface.components.command_input import CommandInput
from sidekick.interface.components.execution_monitor import ExecutionMonitor
from sidekick.interface.components.header import Header
from sidekick.interface.components.task_controls import TaskControls


class SidekickWidget(QWidget):
    """Compact, draggable, always-on-top desktop assistant window."""

    def __init__(
        self,
        controller: TaskController,
        always_on_top: bool = True,
    ) -> None:
        super().__init__()
        self._controller = controller
        self._always_on_top = always_on_top
        self.setObjectName("sidekickWindow")
        self.setWindowTitle("Sidekick")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._apply_window_flags()
        self.setFixedSize(460, 620)

        window_layout = QVBoxLayout(self)
        window_layout.setContentsMargins(14, 14, 14, 14)

        self.card = QWidget()
        self.card.setObjectName("widgetCard")
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(18, 16, 18, 18)
        card_layout.setSpacing(14)
        window_layout.addWidget(self.card)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 4)
        shadow.setColor(Qt.GlobalColor.black)
        self.card.setGraphicsEffect(shadow)

        self.header = Header()
        self.command_input = CommandInput()
        self.task_controls = TaskControls()
        self.execution_monitor = ExecutionMonitor()
        card_layout.addWidget(self.header)
        card_layout.addWidget(self.command_input)
        card_layout.addWidget(self.task_controls)
        card_layout.addWidget(self.execution_monitor, 1)

        self._connect_signals()
        self._apply_theme()
        self._refresh_controls()

    def _apply_window_flags(self) -> None:
        flags = Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
        if self._always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)

    def _connect_signals(self) -> None:
        self.command_input.command_submitted.connect(self._start_task)
        self.command_input.command_availability_changed.connect(
            lambda _available: self._refresh_controls()
        )
        self.task_controls.run_requested.connect(
            lambda: self._start_task(self.command_input.command)
        )
        self.task_controls.pause_requested.connect(self._run_pause)
        self.task_controls.resume_requested.connect(self._run_resume)
        self.task_controls.abort_requested.connect(self._run_abort)

        self._controller.task_changed.connect(self.execution_monitor.set_task)
        self._controller.step_changed.connect(self.execution_monitor.set_step)
        self._controller.progress_changed.connect(
            self.execution_monitor.set_progress
        )
        self._controller.log_message.connect(self.execution_monitor.append_log)
        self._controller.error_occurred.connect(
            self.execution_monitor.show_error
        )
        self._controller.state_changed.connect(self._on_state_changed)
        self._controller.can_start_changed.connect(
            lambda _can_start: self._refresh_controls()
        )
        self._controller.cancellation_requested_changed.connect(
            self._on_cancellation_changed
        )

        self.header.settings_clicked.connect(self._show_settings)
        self.header.minimize_clicked.connect(self.showMinimized)
        self.header.close_clicked.connect(self.close)

    def _start_task(self, command: str) -> None:
        try:
            self._controller.start_task(command)
        except (RuntimeError, ValueError) as error:
            message = str(error)
            self.execution_monitor.append_log(f"ERROR: {message}")
            self.execution_monitor.show_error(message)

    def _run_pause(self) -> None:
        self._run_controller_action(self._controller.pause_task)

    def _run_resume(self) -> None:
        self._run_controller_action(self._controller.resume_task)

    def _run_abort(self) -> None:
        self._run_controller_action(self._controller.abort_task)

    def _run_controller_action(self, action: Callable[[], None]) -> None:
        try:
            action()
        except RuntimeError as error:
            message = str(error)
            self.execution_monitor.append_log(f"ERROR: {message}")
            self.execution_monitor.show_error(message)

    def _on_state_changed(self, state: TaskState) -> None:
        self.execution_monitor.set_state(state)
        self.header.set_status(
            state, self._controller.cancellation_requested
        )
        self._refresh_controls()

    def _on_cancellation_changed(self, cancelling: bool) -> None:
        self.task_controls.set_cancelling(cancelling)
        self.header.set_status(self._controller.state, cancelling)
        self._refresh_controls()

    def _refresh_controls(self) -> None:
        self.task_controls.set_state(
            self._controller.state,
            can_start=self._controller.can_start,
            has_command=bool(self.command_input.command),
        )
        self.command_input.set_enabled(self._controller.can_start)

    def _show_settings(self) -> None:
        menu = QMenu(self)
        always_on_top_action = QAction("Always on top", menu)
        always_on_top_action.setCheckable(True)
        always_on_top_action.setChecked(self._always_on_top)
        always_on_top_action.toggled.connect(self._set_always_on_top)
        menu.addAction(always_on_top_action)
        menu.exec(self.header.settings_button.mapToGlobal(
            self.header.settings_button.rect().bottomLeft()
        ))

    def _set_always_on_top(self, enabled: bool) -> None:
        was_visible = self.isVisible()
        self._always_on_top = enabled
        try:
            self._apply_window_flags()
            if was_visible:
                self.show()
        except RuntimeError as error:
            self._always_on_top = not enabled
            self.execution_monitor.append_log(
                f"ERROR: Could not update window behavior: {error}"
            )

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            """
            QWidget#sidekickWindow {
                background: transparent;
                color: #e8edf5;
                font-size: 13px;
            }
            QWidget#widgetCard {
                background-color: #171c26;
                border: 1px solid #303848;
                border-radius: 18px;
            }
            QLabel#mascot {
                background-color: #8d75ef;
                border-radius: 13px;
                color: white;
                font-size: 16px;
                font-weight: 700;
                min-width: 26px;
                max-width: 26px;
                min-height: 26px;
                max-height: 26px;
            }
            QLabel#appTitle {
                color: #f3f5fa;
                font-size: 15px;
                font-weight: 650;
            }
            QLabel#demoBadge {
                background-color: #342b4c;
                border-radius: 7px;
                color: #c4b8ff;
                font-size: 9px;
                font-weight: 700;
                padding: 3px 6px;
            }
            QLabel#headerStatus, QLabel#monitorStatus {
                color: #aeb8ca;
                font-size: 11px;
            }
            QLabel#statusDot {
                min-width: 8px;
                max-width: 8px;
                min-height: 8px;
                max-height: 8px;
            }
            QToolButton {
                background: transparent;
                border: 1px solid transparent;
                border-radius: 7px;
                color: #aeb8ca;
                min-width: 26px;
                min-height: 26px;
            }
            QToolButton:hover {
                background-color: #2a3241;
                color: #ffffff;
            }
            QToolButton#closeButton:hover {
                background-color: #7f3941;
            }
            QLabel#sectionTitle {
                color: #d7deea;
                font-size: 12px;
                font-weight: 650;
            }
            QPlainTextEdit#commandEditor, QPlainTextEdit#executionLog {
                background-color: #10151e;
                border: 1px solid #303848;
                border-radius: 10px;
                color: #e8edf5;
                padding: 8px;
                selection-background-color: #6654b5;
            }
            QPlainTextEdit#commandEditor:focus {
                border-color: #8d75ef;
            }
            QPushButton {
                background-color: #252d3b;
                border: 1px solid #384356;
                border-radius: 9px;
                color: #e3e9f2;
                min-height: 34px;
                padding: 0 10px;
            }
            QPushButton:hover:enabled {
                background-color: #303a4c;
            }
            QPushButton:disabled {
                color: #657084;
                background-color: #202632;
                border-color: #2b3341;
            }
            QPushButton#submitButton, QPushButton#primaryButton {
                background-color: #765ee0;
                border-color: #8d75ef;
                color: white;
                font-weight: 650;
            }
            QPushButton#submitButton:hover:enabled,
            QPushButton#primaryButton:hover:enabled {
                background-color: #8873ed;
            }
            QPushButton#dangerButton {
                color: #f3a2a4;
            }
            QLabel#taskDescription {
                color: #edf1f8;
                font-weight: 600;
            }
            QLabel#currentStep {
                color: #aeb8ca;
                font-size: 11px;
            }
            QLabel#errorMessage {
                color: #ff9299;
                font-size: 11px;
            }
            QProgressBar#taskProgress {
                background-color: #262e3b;
                border: none;
                border-radius: 4px;
                color: #e8edf5;
                height: 8px;
                text-align: center;
            }
            QProgressBar#taskProgress::chunk {
                background-color: #8d75ef;
                border-radius: 4px;
            }
            QPlainTextEdit#executionLog {
                color: #abb7ca;
                font-family: monospace;
                font-size: 10px;
            }
            QMenu {
                background-color: #202632;
                border: 1px solid #384356;
                color: #e8edf5;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 24px 6px 8px;
            }
            QMenu::item:selected {
                background-color: #303a4c;
            }
            """
        )

    def closeEvent(self, event: QCloseEvent) -> None:
        """Stop cooperative work before allowing the application to close."""
        if not self._controller.shutdown():
            event.ignore()
            return
        event.accept()
