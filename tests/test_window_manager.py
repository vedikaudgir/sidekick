"""Offscreen tests for panel docking, visibility, and resizing."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QTimer, Qt
from PySide6.QtWidgets import QApplication, QWidget

from sidekick.execution.controller import TaskController
from sidekick.execution.demo_executor import DemoExecutor
from sidekick.execution.task_state import TaskState
from sidekick.interface.global_shortcut import GlobalShortcut
from sidekick.interface.widget import SidekickWidget
from sidekick.interface.window_manager import DockingManager


class WindowManagerTests(unittest.TestCase):
    """Verify geometry and visibility without changing task lifecycle code."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._application = QApplication.instance() or QApplication([])

    def wait_for(self, condition: object, timeout_ms: int = 1500) -> None:
        event_loop = QEventLoop()
        timeout = QTimer()
        timeout.setSingleShot(True)
        timeout.timeout.connect(event_loop.quit)
        timer = QTimer()
        timer.setInterval(10)
        timer.timeout.connect(
            lambda: event_loop.quit() if condition() else None
        )
        timer.start()
        timeout.start(timeout_ms)
        if not condition():
            event_loop.exec()
        timer.stop()
        self.assertTrue(condition())

    def test_panel_docks_resizes_and_toggles_with_edge_handle(self) -> None:
        panel = QWidget(
            None,
            Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint,
        )
        manager = DockingManager(
            panel,
            initial_width=380,
            animation_duration_ms=30,
        )
        self.addCleanup(manager.edge_handle.close)
        self.addCleanup(panel.close)

        manager.show_panel()
        self.wait_for(lambda: manager._animation.state().value == 0)
        available = QApplication.primaryScreen().availableGeometry()
        self.assertEqual(panel.geometry().right(), available.right())
        self.assertEqual(panel.geometry().top(), available.top())
        self.assertEqual(panel.height(), available.height())
        self.assertEqual(panel.width(), 380)
        self.assertFalse(manager.edge_handle.isVisible())

        manager.resize_panel(460)
        self.assertEqual(panel.width(), 460)
        self.assertEqual(panel.geometry().right(), available.right())

        manager.hide_panel()
        self.wait_for(lambda: not panel.isVisible())
        self.assertTrue(manager.edge_handle.isVisible())
        manager.toggle()
        self.wait_for(lambda: panel.isVisible() and manager.panel_visible)
        manager.hide_panel()
        self.wait_for(lambda: not panel.isVisible())

    def test_hiding_panel_does_not_stop_a_running_task(self) -> None:
        controller = TaskController(DemoExecutor(step_duration=0.12))
        panel = SidekickWidget(controller, always_on_top=False)
        manager = DockingManager(panel, animation_duration_ms=20)
        self.addCleanup(manager.edge_handle.close)
        self.addCleanup(panel.close)

        manager.show_panel()
        panel.command_input.editor.setPlainText("Keep running while hidden")
        panel.command_input.submit()
        self.assertIs(controller.state, TaskState.RUNNING)

        manager.hide_panel()
        self.wait_for(lambda: not panel.isVisible())
        self.wait_for(lambda: controller.state is TaskState.COMPLETED, 3000)
        self.assertEqual(controller.progress, 100)

        manager.show_panel()
        self.wait_for(lambda: panel.isVisible() and manager.panel_visible)
        self.assertEqual(panel.execution_monitor.progress_bar.value(), 100)
        self.assertIs(controller.state, TaskState.COMPLETED)

    def test_global_shortcut_syntax_is_validated_and_normalized(self) -> None:
        self.assertEqual(
            GlobalShortcut.pynput_sequence("ctrl+shift+space"),
            "<ctrl>+<shift>+<space>",
        )
        self.assertEqual(
            GlobalShortcut.pynput_sequence("command+alt+k"),
            "<cmd>+<alt>+k",
        )
        with self.assertRaises(ValueError):
            GlobalShortcut.pynput_sequence("space")


if __name__ == "__main__":
    unittest.main()
