"""Explicitly simulated execution backend."""

from collections.abc import Sequence

from sidekick.execution.base_executor import BaseExecutor, ExecutionControl


class DemoExecutor(BaseExecutor):
    """Simulate task progress without interacting with the computer."""

    def __init__(self, step_duration: float = 0.65) -> None:
        if step_duration < 0:
            raise ValueError("step_duration must not be negative.")
        self._step_duration = step_duration

    def create_steps(self, command: str) -> Sequence[str]:
        """Create a small, clearly simulated sequence for a command."""
        if not command.strip():
            raise ValueError("A task command cannot be empty.")
        return (
            "Interpret the submitted command (simulation only)",
            "Prepare a simulated task plan",
            "Finish without controlling applications or devices",
        )

    def execute_step(self, step: str, control: ExecutionControl) -> None:
        """Wait cooperatively to make demo progress observable."""
        control.wait(self._step_duration)
