"""Right-side assistant panel."""

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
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
from sidekick.interface.window_manager import ResizeGrip


class SidekickWidget(QWidget):
    """Resizable, full-height panel with task controls independent of visibility."""

    hide_requested = Signal()
    width_requested = Signal(int)

    def __init__(
        self,
        controller: TaskController,
        always_on_top: bool = True,
        global_shortcut: str = "ctrl+shift+space",
    ) -> None:
        super().__init__()
        self._controller = controller
        self._always_on_top = always_on_top
        self._global_shortcut = global_shortcut
        self.setObjectName("sidekickWindow")
        self.setWindowTitle("Sidekick")
        self.setWindowFlags(self._window_flags())
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMinimumWidth(300)
        self.setMaximumWidth(640)
        self.resize(380, 700)

        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.resize_grip = ResizeGrip(self)
        self.resize_grip.width_requested.connect(self.width_requested)
        root_layout.addWidget(self.resize_grip)

        content = QWidget()
        content.setObjectName("panelContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(16, 14, 16, 16)
        content_layout.setSpacing(14)
        root_layout.addWidget(content, 1)

        self.header = Header()
        self.welcome_label = QLabel(
            "What can I help you with?\n\n"
            "Submit a command to start a simulated task."
        )
        self.welcome_label.setObjectName("welcomeMessage")
        self.welcome_label.setWordWrap(True)
        self.welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.execution_monitor = ExecutionMonitor()
        self.task_controls = TaskControls()
        self.command_input = CommandInput()
        content_layout.addWidget(self.header)
        content_layout.addWidget(self.welcome_label)
        content_layout.addWidget(self.execution_monitor, 1)
        content_layout.addWidget(self.task_controls)
        content_layout.addWidget(self.command_input)

        self._connect_signals()
        self._apply_theme()
        self._refresh_controls()

    def _window_flags(self) -> Qt.WindowType:
        flags = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
        if self._always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        return flags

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
        self.header.new_task_clicked.connect(self._new_task)
        self.header.hide_clicked.connect(self.hide_requested)

    def _start_task(self, command: str) -> None:
        try:
            self._controller.start_task(command)
            self.welcome_label.hide()
        except (RuntimeError, ValueError) as error:
            message = str(error)
            self.execution_monitor.append_log(f"ERROR: {message}")
            self.execution_monitor.show_error(message)

    def _new_task(self) -> None:
        if self._controller.can_start:
            self.command_input.editor.clear()
            self.command_input.editor.setFocus()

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
        self.welcome_label.setVisible(
            state is TaskState.IDLE and not self._controller.task_description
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

    @Slot(str)
    def append_system_log(self, message: str) -> None:
        """Append platform service messages from the Qt application thread."""
        self.execution_monitor.append_log(message)

    def _show_settings(self) -> None:
        menu = QMenu(self)
        shortcut_action = QAction(
            f"Toggle panel: {self._global_shortcut}", menu
        )
        shortcut_action.setEnabled(False)
        menu.addAction(shortcut_action)
        menu.addSeparator()

        always_on_top_action = QAction("Always on top", menu)
        always_on_top_action.setCheckable(True)
        always_on_top_action.setChecked(self._always_on_top)
        always_on_top_action.toggled.connect(self._set_always_on_top)
        menu.addAction(always_on_top_action)
        menu.addAction("Quit Sidekick", QApplication.quit)
        menu.exec(
            self.header.settings_button.mapToGlobal(
                self.header.settings_button.rect().bottomLeft()
            )
        )

    def _set_always_on_top(self, enabled: bool) -> None:
        self._always_on_top = enabled
        was_visible = self.isVisible()
        self.setWindowFlags(self._window_flags())
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        if was_visible:
            self.show()
            self.width_requested.emit(self.width())

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            """
            QWidget#sidekickWindow {
                background-color: #17191c;
                color: #e8e9eb;
                font-size: 13px;
            }
            QWidget#panelContent {
                background-color: #17191c;
                border-left: 1px solid #303338;
            }
            QWidget#resizeGrip {
                background-color: #17191c;
            }
            QWidget#resizeGrip:hover {
                background-color: #4a4e54;
            }
            QLabel#mascot {
                background-color: #35393e;
                border: 1px solid #4a4e54;
                border-radius: 10px;
                color: #f0f1f2;
                font-size: 14px;
                font-weight: 700;
                min-width: 24px;
                max-width: 24px;
                min-height: 24px;
                max-height: 24px;
            }
            QLabel#appTitle {
                color: #f2f3f4;
                font-size: 15px;
                font-weight: 650;
            }
            QLabel#demoBadge {
                background-color: #2b2e32;
                border-radius: 6px;
                color: #b7bbc0;
                font-size: 9px;
                font-weight: 700;
                padding: 3px 6px;
            }
            QLabel#headerStatus, QLabel#monitorStatus {
                color: #a6abb2;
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
                border-radius: 6px;
                color: #b7bbc0;
                min-width: 27px;
                min-height: 27px;
            }
            QToolButton:hover {
                background-color: #2b2e32;
                color: #ffffff;
            }
            QLabel#sectionTitle {
                color: #d7d9dc;
                font-size: 12px;
                font-weight: 650;
            }
            QLabel#welcomeMessage {
                background-color: #202327;
                border: 1px solid #303338;
                border-radius: 12px;
                color: #d6d8db;
                padding: 18px;
            }
            QPlainTextEdit#commandEditor, QPlainTextEdit#executionLog {
                background-color: #202327;
                border: 1px solid #383c41;
                border-radius: 9px;
                color: #e5e6e8;
                padding: 8px;
                selection-background-color: #555b63;
            }
            QPlainTextEdit#commandEditor:focus {
                border-color: #747a82;
            }
            QPushButton {
                background-color: #292c30;
                border: 1px solid #42464c;
                border-radius: 8px;
                color: #e0e1e3;
                min-height: 33px;
                padding: 0 10px;
            }
            QPushButton:hover:enabled {
                background-color: #35393e;
            }
            QPushButton:disabled {
                color: #777c83;
                background-color: #24272a;
                border-color: #34373b;
            }
            QPushButton#submitButton, QPushButton#primaryButton {
                background-color: #e3e4e6;
                border-color: #e3e4e6;
                color: #202226;
                font-weight: 650;
            }
            QPushButton#submitButton:hover:enabled,
            QPushButton#primaryButton:hover:enabled {
                background-color: #ffffff;
            }
            QPushButton#dangerButton {
                color: #dda6a3;
            }
            QLabel#taskDescription {
                color: #eceef0;
                font-weight: 600;
            }
            QLabel#currentStep {
                color: #aeb2b8;
                font-size: 11px;
            }
            QLabel#errorMessage {
                color: #e1a09d;
                font-size: 11px;
            }
            QProgressBar#taskProgress {
                background-color: #303338;
                border: none;
                border-radius: 4px;
                color: #e8e9eb;
                height: 7px;
                text-align: center;
            }
            QProgressBar#taskProgress::chunk {
                background-color: #aeb3ba;
                border-radius: 4px;
            }
            QPlainTextEdit#executionLog {
                color: #b8bdc4;
                font-family: monospace;
                font-size: 10px;
            }
            QMenu {
                background-color: #24272a;
                border: 1px solid #42464c;
                color: #e8e9eb;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 24px 6px 8px;
            }
            QMenu::item:selected {
                background-color: #35393e;
            }
            """
        )
