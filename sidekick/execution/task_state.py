"""Task lifecycle states."""

from enum import Enum


class TaskState(str, Enum):
    """States a task can occupy during its lifecycle."""

    IDLE = "Idle"
    RUNNING = "Running"
    PAUSED = "Paused"
    ABORTED = "Aborted"
    COMPLETED = "Completed"
    FAILED = "Failed"
