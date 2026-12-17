"""Sidekick desktop application entry point."""

import sys

from PySide6.QtWidgets import QApplication

from sidekick.config import load_settings
from sidekick.execution.controller import TaskController
from sidekick.execution.demo_executor import DemoExecutor
from sidekick.interface.widget import SidekickWidget


def main() -> int:
    """Create the Qt application and show the Sidekick widget."""
    settings = load_settings()
    application = QApplication.instance()
    if application is None:
        application = QApplication(sys.argv)
    application.setApplicationName(settings.project_name)
    application.setQuitOnLastWindowClosed(True)

    controller = TaskController(DemoExecutor())
    widget = SidekickWidget(
        controller,
        always_on_top=settings.always_on_top,
    )
    application.aboutToQuit.connect(controller.shutdown)
    widget.show()
    return application.exec()
