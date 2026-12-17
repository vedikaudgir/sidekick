"""Multiline command editor and submit control."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class CommandEditor(QPlainTextEdit):
    """Submit on Enter while preserving Shift+Enter for new lines."""

    submitted = Signal()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        submit_keys = {Qt.Key.Key_Return, Qt.Key.Key_Enter}
        shift_pressed = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if event.key() in submit_keys and not shift_pressed:
            self.submitted.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class CommandInput(QWidget):
    """Command entry component that rejects empty submissions."""

    command_submitted = Signal(str)
    command_availability_changed = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        label = QLabel("What would you like to do?")
        label.setObjectName("sectionTitle")
        layout.addWidget(label)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.editor = CommandEditor()
        self.editor.setObjectName("commandEditor")
        self.editor.setPlaceholderText("Tell Sidekick what to do...")
        self.editor.setFixedHeight(82)
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.submitted.connect(self.submit)

        self.submit_button = QPushButton("Submit")
        self.submit_button.setObjectName("submitButton")
        self.submit_button.setFixedWidth(82)
        self.submit_button.setEnabled(False)
        self.submit_button.clicked.connect(self.submit)
        row.addWidget(self.editor, 1)
        row.addWidget(self.submit_button, 0, Qt.AlignmentFlag.AlignBottom)
        layout.addLayout(row)

    @property
    def command(self) -> str:
        """Return the current command text."""
        return self.editor.toPlainText().strip()

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable command editing and submission."""
        self.editor.setEnabled(enabled)
        self._refresh_submit_button()

    def submit(self) -> None:
        """Emit a non-empty command for the task controller."""
        command = self.command
        if command:
            self.command_submitted.emit(command)

    def _on_text_changed(self) -> None:
        self._refresh_submit_button()
        self.command_availability_changed.emit(bool(self.command))

    def _refresh_submit_button(self) -> None:
        available = bool(self.command) and self.editor.isEnabled()
        self.submit_button.setEnabled(available)
