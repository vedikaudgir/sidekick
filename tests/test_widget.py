"""Offscreen UI tests for the Sidekick widget."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QTimer, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest

from sidekick.execution.controller import TaskController
from sidekick.execution.demo_executor import DemoExecutor
from sidekick.execution.task_state import TaskState
from sidekick.interface.widget import SidekickWidget


class SidekickWidgetTests(unittest.TestCase):
    """Verify command submission and visible control states."""

    @classmethod
    def setUpClass(cls) -> None:
        from PySide6.QtWidgets import QApplication

        cls._application = QApplication.instance()
        if cls._application is None:
            cls._application = QApplication([])

    def wait_for_state(
        self,
        controller: TaskController,
        expected: TaskState,
        timeout_seconds: float = 5.0,
    ) -> None:
        if controller.state is not expected:
            event_loop = QEventLoop()
            timeout = QTimer()
            timeout.setSingleShot(True)

            def on_state_changed(state: TaskState) -> None:
                if state is expected:
                    event_loop.quit()

            controller.state_changed.connect(on_state_changed)
            timeout.timeout.connect(event_loop.quit)
            timeout.start(round(timeout_seconds * 1000))
            event_loop.exec()
            controller.state_changed.disconnect(on_state_changed)
        self.assertIs(controller.state, expected)

    def test_empty_submission_is_disabled_and_task_controls_update(self) -> None:
        controller = TaskController(DemoExecutor(step_duration=0.02))
        widget = SidekickWidget(controller, always_on_top=False)
        self.addCleanup(widget.close)

        self.assertFalse(widget.command_input.submit_button.isEnabled())
        self.assertFalse(widget.task_controls.run_button.isEnabled())

        widget.command_input.editor.setPlainText("Organize my downloads")
        self.assertTrue(widget.command_input.submit_button.isEnabled())
        self.assertTrue(widget.task_controls.run_button.isEnabled())

        widget.command_input.submit_button.click()
        self.assertIs(controller.state, TaskState.RUNNING)
        self.assertTrue(widget.task_controls.pause_button.isEnabled())
        self.assertTrue(widget.task_controls.abort_button.isEnabled())
        self.assertFalse(widget.command_input.editor.isEnabled())

        self.wait_for_state(controller, TaskState.COMPLETED)
        self.assertEqual(widget.execution_monitor.progress_bar.value(), 100)
        self.assertTrue(widget.command_input.editor.isEnabled())
        self.assertTrue(widget.task_controls.run_button.isEnabled())

    def test_shift_enter_inserts_newline(self) -> None:
        widget = SidekickWidget(
            TaskController(DemoExecutor(step_duration=0.01)),
            always_on_top=False,
        )
        self.addCleanup(widget.close)
        editor = widget.command_input.editor
        editor.setPlainText("First line")
        editor.moveCursor(QTextCursor.MoveOperation.End)
        editor.setFocus()
        QTest.keyClick(
            editor,
            Qt.Key.Key_Return,
            Qt.KeyboardModifier.ShiftModifier,
        )
        QTest.keyClicks(editor, "Second line")

        self.assertEqual(editor.toPlainText(), "First line\nSecond line")


if __name__ == "__main__":
    unittest.main()
