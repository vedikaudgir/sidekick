"""Tests for task lifecycle, cooperative control, and worker cleanup."""

import os
import unittest
from collections.abc import Sequence

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from sidekick.execution.base_executor import (
    BaseExecutor,
    ExecutionControl,
)
from sidekick.execution.controller import TaskController
from sidekick.execution.demo_executor import DemoExecutor
from sidekick.execution.task_state import TaskState


class FailingExecutor(BaseExecutor):
    """Backend used to verify worker exception handling."""

    def create_steps(self, command: str) -> Sequence[str]:
        return ("Fail deliberately in the test backend",)

    def execute_step(self, step: str, control: ExecutionControl) -> None:
        raise RuntimeError("expected test failure")


class TaskControllerTests(unittest.TestCase):
    """Exercise valid and invalid task lifecycle operations."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._application = QApplication.instance() or QApplication([])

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

    def wait_interval(self, duration_ms: int) -> None:
        event_loop = QEventLoop()
        QTimer.singleShot(duration_ms, event_loop.quit)
        event_loop.exec()

    def test_start_completes_and_can_start_another_task(self) -> None:
        controller = TaskController(DemoExecutor(step_duration=0.01))
        logs: list[str] = []
        controller.log_message.connect(logs.append)

        controller.start_task("Summarize my notes")
        self.assertIs(controller.state, TaskState.RUNNING)
        with self.assertRaises(RuntimeError):
            controller.start_task("Duplicate task")

        self.wait_for_state(controller, TaskState.COMPLETED)
        self.assertEqual(controller.progress, 100)
        self.assertTrue(controller.can_start)
        self.assertTrue(any("DEMO MODE" in message for message in logs))

        controller.start_task("Run a second demo")
        self.wait_for_state(controller, TaskState.COMPLETED)

    def test_pause_holds_progress_and_resume_continues_task(self) -> None:
        controller = TaskController(DemoExecutor(step_duration=0.18))
        controller.start_task("Pause this simulated task")
        self.wait_interval(35)

        controller.pause_task()
        self.assertIs(controller.state, TaskState.PAUSED)
        paused_progress = controller.progress
        self.wait_interval(120)
        self.assertEqual(controller.progress, paused_progress)

        controller.resume_task()
        self.wait_for_state(controller, TaskState.COMPLETED)
        self.assertEqual(controller.progress, 100)

    def test_abort_cancels_worker_and_cleans_up_thread(self) -> None:
        controller = TaskController(DemoExecutor(step_duration=1.0))
        controller.start_task("Cancel this simulated task")
        self.wait_interval(35)
        controller.abort_task()

        self.wait_for_state(controller, TaskState.ABORTED)
        self.assertFalse(controller.worker_running)
        self.assertTrue(controller.can_start)
        self.assertLess(controller.progress, 100)

    def test_executor_failure_is_reported_and_sets_failed_state(self) -> None:
        controller = TaskController(FailingExecutor())
        errors: list[str] = []
        controller.error_occurred.connect(errors.append)

        controller.start_task("Trigger the test failure")
        self.wait_for_state(controller, TaskState.FAILED)

        self.assertTrue(any("expected test failure" in error for error in errors))
        self.assertTrue(controller.can_start)

    def test_invalid_operations_and_empty_commands_are_rejected(self) -> None:
        controller = TaskController(DemoExecutor(step_duration=0.05))

        with self.assertRaises(ValueError):
            controller.start_task("  ")
        with self.assertRaises(RuntimeError):
            controller.pause_task()
        with self.assertRaises(RuntimeError):
            controller.resume_task()
        with self.assertRaises(RuntimeError):
            controller.abort_task()

        controller.start_task("Valid command")
        with self.assertRaises(RuntimeError):
            controller.resume_task()
        controller.abort_task()
        with self.assertRaises(RuntimeError):
            controller.abort_task()
        self.wait_for_state(controller, TaskState.ABORTED)

    def test_shutdown_stops_an_active_worker(self) -> None:
        controller = TaskController(DemoExecutor(step_duration=1.0))
        controller.start_task("Stop on application exit")

        self.assertTrue(controller.shutdown(timeout_ms=1000))
        self.wait_for_state(controller, TaskState.ABORTED)
        self.assertFalse(controller.worker_running)


if __name__ == "__main__":
    unittest.main()
