"""Cross-platform global shortcut registration using pynput."""

import sys
from typing import Protocol

from PySide6.QtCore import QObject, QTimer, Signal


class _GlobalHotKeyListener(Protocol):
    """Operations required from the platform listener."""

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def is_alive(self) -> bool: ...

    def join(self, timeout: float | None = None) -> None: ...


class GlobalShortcut(QObject):
    """Register a system-wide hotkey and forward activation to Qt."""

    activated = Signal()
    status_changed = Signal(str)

    def __init__(self, shortcut: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.shortcut = shortcut
        self._listener: _GlobalHotKeyListener | None = None

    @staticmethod
    def pynput_sequence(shortcut: str) -> str:
        """Convert a plus-separated shortcut into pynput's hotkey syntax."""
        tokens = [token.strip().lower() for token in shortcut.split("+")]
        if len(tokens) < 2 or any(not token for token in tokens):
            raise ValueError("A global shortcut needs a key and a modifier.")
        modifiers = {
            "ctrl",
            "control",
            "alt",
            "shift",
            "cmd",
            "command",
        }
        formatted = []
        for token in tokens:
            if token in {"control", "ctrl"}:
                token = "ctrl"
            elif token == "command":
                token = "cmd"
            use_brackets = token in modifiers or len(token) > 1
            formatted.append(f"<{token}>" if use_brackets else token)
        if not any(token.strip("<>") in modifiers for token in formatted[:-1]):
            raise ValueError("A global shortcut must include a modifier.")
        return "+".join(formatted)

    def start(self) -> bool:
        """Attempt registration and report unavailable or invalid shortcuts."""
        if self._listener is not None:
            return True
        try:
            self._check_platform_permission()
            from pynput import keyboard

            sequence = self.pynput_sequence(self.shortcut)
            listener: _GlobalHotKeyListener = keyboard.GlobalHotKeys(
                {sequence: self.activated.emit}
            )
            listener.start()
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            self._listener = None
            self.status_changed.emit(
                f"Global shortcut unavailable ({self.shortcut}): {error}"
            )
            return False

        self._listener = listener
        self.status_changed.emit(
            f"Global shortcut active: {self.shortcut}"
        )
        QTimer.singleShot(500, self._check_listener)
        return True

    @staticmethod
    def _check_platform_permission() -> None:
        """Check macOS accessibility permission before starting its key hook."""
        if sys.platform != "darwin":
            return
        try:
            from ApplicationServices import AXIsProcessTrusted
        except ImportError as error:
            raise RuntimeError(
                "macOS accessibility permission could not be checked."
            ) from error
        if not AXIsProcessTrusted():
            raise PermissionError(
                "Grant Sidekick accessibility permission in System Settings "
                "under Privacy & Security > Accessibility, then restart it."
            )

    def stop(self) -> None:
        """Unregister the hotkey listener when the application exits."""
        listener = self._listener
        self._listener = None
        if listener is not None:
            listener.stop()

    def _check_listener(self) -> None:
        listener = self._listener
        if listener is None:
            return
        if listener.is_alive():
            QTimer.singleShot(1000, self._check_listener)
            return

        self._listener = None
        try:
            listener.join(0)
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            self.status_changed.emit(
                f"Global shortcut stopped ({self.shortcut}): {error}"
            )
        else:
            self.status_changed.emit(
                f"Global shortcut listener stopped unexpectedly ({self.shortcut})."
            )
