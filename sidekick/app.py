"""Sidekick desktop application entry point."""

import sys

from PySide6.QtWidgets import QApplication

from sidekick.config import load_settings
from sidekick.execution.controller import TaskController
from sidekick.execution.demo_executor import DemoExecutor
from sidekick.interface.global_shortcut import GlobalShortcut
from sidekick.interface.widget import SidekickWidget
from sidekick.interface.window_manager import DockingManager


def main() -> int:
    """Create the Qt application and show the Sidekick widget."""
    settings = load_settings()
    application = QApplication.instance()
    if application is None:
        application = QApplication(sys.argv)
    application.setApplicationName(settings.project_name)
    application.setQuitOnLastWindowClosed(False)

    controller = TaskController(DemoExecutor())
    widget = SidekickWidget(
        controller,
        always_on_top=settings.always_on_top,
        global_shortcut=settings.global_shortcut,
    )
    docking = DockingManager(widget)
    shortcut = GlobalShortcut(settings.global_shortcut, application)
    shortcut.activated.connect(docking.toggle)
    shortcut.status_changed.connect(widget.append_system_log)
    application.aboutToQuit.connect(controller.shutdown)
    application.aboutToQuit.connect(shortcut.stop)
    docking.show_panel()
    shortcut.start()
    return application.exec()
