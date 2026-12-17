"""Screen-aware docking, panel animation, and edge resizing."""

from PySide6.QtCore import (
    QEasingCurve,
    QObject,
    QPoint,
    Property,
    QPropertyAnimation,
    QRect,
    QTimer,
    Qt,
    Slot,
    Signal,
)
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QToolButton,
    QWidget,
)


class ResizeGrip(QWidget):
    """Narrow left-edge grip used to adjust sidebar width."""

    width_requested = Signal(int)

    def __init__(self, panel: QWidget) -> None:
        super().__init__(panel)
        self.setObjectName("resizeGrip")
        self.setFixedWidth(5)
        self.setCursor(Qt.CursorShape.SizeHorCursor)
        self._start_x: int | None = None
        self._start_width = 0

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() is Qt.MouseButton.LeftButton:
            self._start_x = event.globalPosition().toPoint().x()
            self._start_width = self.window().width()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._start_x is not None and event.buttons() & Qt.MouseButton.LeftButton:
            delta = event.globalPosition().toPoint().x() - self._start_x
            self.width_requested.emit(self._start_width - delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._start_x = None
        super().mouseReleaseEvent(event)


class EdgeHandle(QWidget):
    """Small persistent clickable handle displayed while the panel is hidden."""

    clicked = Signal()

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.setObjectName("edgeHandle")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(24, 76)
        self.setStyleSheet(
            """
            QWidget#edgeHandle {
                background-color: #24272a;
                border: 1px solid #44484e;
                border-right: none;
                border-top-left-radius: 9px;
                border-bottom-left-radius: 9px;
            }
            QToolButton {
                background: transparent;
                border: none;
                color: #e2e4e6;
                font-size: 19px;
                min-width: 22px;
                min-height: 70px;
            }
            QToolButton:hover {
                color: white;
                background-color: #35393e;
                border-top-left-radius: 8px;
                border-bottom-left-radius: 8px;
            }
            """
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.button = QToolButton(self)
        self.button.setText("‹")
        self.button.setToolTip("Show Sidekick")
        self.button.setAccessibleName("Show Sidekick panel")
        layout.addWidget(self.button)
        self.button.clicked.connect(self.clicked)


class DockingManager(QObject):
    """Keep the assistant panel docked to a display work area's right edge."""

    visibility_changed = Signal(bool)

    def __init__(
        self,
        panel: QWidget,
        initial_width: int = 380,
        animation_duration_ms: int = 180,
    ) -> None:
        super().__init__(panel)
        self._panel = panel
        self._panel.setMinimumWidth(300)
        self._panel.setMaximumWidth(640)
        self._panel.resize(initial_width, 700)
        self._target_visible = False
        self._animation_duration_ms = animation_duration_ms
        self._screen = QApplication.primaryScreen()
        self._watched_screens: set[int] = set()
        self._animation = QPropertyAnimation(
            self, b"panelGeometry", self
        )
        self._animation.setDuration(animation_duration_ms)
        self._animation.finished.connect(self._finish_transition)

        self.edge_handle = EdgeHandle()
        self.edge_handle.clicked.connect(self.show_panel)
        hide_requested = getattr(self._panel, "hide_requested", None)
        if hide_requested is not None:
            hide_requested.connect(self.hide_panel)
        width_requested = getattr(self._panel, "width_requested", None)
        if width_requested is not None:
            width_requested.connect(self.resize_panel)

        application = QApplication.instance()
        if application is not None:
            application.screenAdded.connect(self._on_screen_added)
            application.screenRemoved.connect(self._on_screen_removed)
        self._watch_screens()
        self._position_hidden()
        self.edge_handle.show()

    def get_panel_geometry(self) -> QRect:
        """Return the panel's current geometry for Qt property animation."""
        return self._panel.geometry()

    def set_panel_geometry(self, geometry: QRect) -> None:
        """Set panel geometry during a show or hide transition."""
        self._panel.setGeometry(geometry)

    panelGeometry = Property(QRect, get_panel_geometry, set_panel_geometry)

    @property
    def panel_visible(self) -> bool:
        """Return the requested visibility, including an active animation."""
        return self._target_visible

    @Slot()
    def show_panel(self) -> None:
        """Slide the panel in without explicitly activating its window."""
        if self._target_visible and self._panel.isVisible():
            return
        self._target_visible = True
        self._animation.stop()
        self._watch_screens()
        self._fit_to_available_geometry()
        target = self._visible_geometry()
        if not self._panel.isVisible():
            self._panel.setGeometry(self._hidden_geometry())
            self._panel.show()
        self.edge_handle.hide()
        self._animate_to(target, QEasingCurve.Type.OutCubic)
        self.visibility_changed.emit(True)

    @Slot()
    def hide_panel(self) -> None:
        """Slide the panel away while leaving the task controller untouched."""
        if not self._target_visible:
            return
        self._target_visible = False
        self._animation.stop()
        self._animate_to(
            self._hidden_geometry(),
            QEasingCurve.Type.InCubic,
        )
        self.visibility_changed.emit(False)

    @Slot()
    def toggle(self) -> None:
        """Toggle panel visibility."""
        if self._target_visible:
            self.hide_panel()
        else:
            self.show_panel()

    def resize_panel(self, requested_width: int) -> None:
        """Resize the panel while keeping its right edge attached to the screen."""
        available = self._available_geometry()
        width = max(300, min(640, requested_width, available.width()))
        self._panel.resize(width, available.height())
        self._reposition()

    def _animate_to(
        self,
        target: QRect,
        easing: QEasingCurve.Type,
    ) -> None:
        self._animation.setStartValue(self._panel.geometry())
        self._animation.setEndValue(target)
        self._animation.setEasingCurve(easing)
        self._animation.start()

    def _finish_transition(self) -> None:
        if self._target_visible:
            self._panel.setGeometry(self._visible_geometry())
            self._panel.show()
            self.edge_handle.hide()
        else:
            self._panel.hide()
            self._position_handle()
            self.edge_handle.show()

    def _visible_geometry(self) -> QRect:
        area = self._available_geometry()
        if area.isEmpty():
            return QRect()
        width = min(self._panel.width(), area.width())
        return QRect(area.right() - width + 1, area.top(), width, area.height())

    def _hidden_geometry(self) -> QRect:
        visible = self._visible_geometry()
        area = self._available_geometry()
        if area.isEmpty():
            return QRect()
        visible.moveLeft(area.right() + 1)
        return visible

    def _fit_to_available_geometry(self) -> None:
        area = self._available_geometry()
        if area.isEmpty():
            return
        width = max(1, min(self._panel.width(), area.width()))
        self._panel.resize(width, area.height())

    def _available_geometry(self) -> QRect:
        screens = QApplication.screens()
        if self._screen not in screens:
            self._screen = QApplication.primaryScreen()
        if self._screen is None:
            return QRect()
        return self._screen.availableGeometry()

    def _position_hidden(self) -> None:
        self._panel.setGeometry(self._hidden_geometry())
        self._position_handle()

    def _position_handle(self) -> None:
        area = self._available_geometry()
        if area.isEmpty():
            self.edge_handle.hide()
            return
        x = area.right() - self.edge_handle.width() + 1
        y = area.top() + max(
            0, (area.height() - self.edge_handle.height()) // 2
        )
        self.edge_handle.move(QPoint(x, y))

    def _reposition(self) -> None:
        if self._available_geometry().isEmpty():
            return
        self._fit_to_available_geometry()
        if self._target_visible:
            self._panel.setGeometry(self._visible_geometry())
        else:
            self._panel.setGeometry(self._hidden_geometry())
        self._position_handle()

    def _watch_screens(self) -> None:
        screens = QApplication.screens()
        active_screen_ids = {id(screen) for screen in screens}
        self._watched_screens.intersection_update(active_screen_ids)
        for screen in screens:
            screen_id = id(screen)
            if screen_id in self._watched_screens:
                continue
            screen.availableGeometryChanged.connect(
                self._schedule_reposition
            )
            screen.geometryChanged.connect(self._schedule_reposition)
            self._watched_screens.add(screen_id)

    def _schedule_reposition(self, *_args: object) -> None:
        QTimer.singleShot(0, self._reposition)

    def _on_screen_added(self, _screen: object) -> None:
        self._watch_screens()
        self._reposition()

    def _on_screen_removed(self, _screen: object) -> None:
        if self._screen not in QApplication.screens():
            self._screen = QApplication.primaryScreen()
        self._watch_screens()
        self._reposition()
