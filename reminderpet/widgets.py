"""Small reusable widgets: the draggable title bar and a task row."""
from __future__ import annotations

import html

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .deadlines import time_left_text


class DragBar(QWidget):
    """Small title bar that lets the frameless widget be dragged."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._drag_offset = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None


class TaskRow(QFrame):
    complete_requested = Signal(str)
    edit_requested = Signal(str)
    remove_requested = Signal(str)

    def __init__(
        self, task: dict, parent: QWidget | None = None, can_complete: bool = True
    ) -> None:
        super().__init__(parent)
        self.task_id = task["id"]
        self.setObjectName("taskRow")
        # Keep each row at its natural height so a long list scrolls instead of
        # squashing; resizeEvent grows it to fit wrapped text.
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        row = QHBoxLayout(self)
        row.setContentsMargins(10, 7, 8, 7)
        row.setSpacing(8)

        # Title on top, with the due/countdown details underneath it.
        text_column = QVBoxLayout()
        text_column.setSpacing(1)
        title = html.escape(task["title"])
        if task.get("done", False):
            title = f"<s>{title}</s>"
        self.title_label = QLabel(title)
        self.title_label.setWordWrap(True)
        self.title_label.setTextFormat(Qt.TextFormat.RichText)
        text_column.addWidget(self.title_label)

        self.time_left = QLabel()
        self.time_left.setObjectName("timeLeft")
        self.time_left.setWordWrap(True)
        text_column.addWidget(self.time_left)
        row.addLayout(text_column, 1)
        self.update_time_left(task)

        self.complete_button = QPushButton("Complete")
        self.complete_button.setEnabled(can_complete and not task.get("done", False))
        if not can_complete:
            self.complete_button.setToolTip("You can complete this on its next scheduled day.")
        self.complete_button.clicked.connect(
            lambda _checked=False: self.complete_requested.emit(self.task_id)
        )
        row.addWidget(self.complete_button)

        edit_button = QPushButton("✎")
        edit_button.setObjectName("iconButton")
        edit_button.setToolTip("Edit task")
        edit_button.setFixedWidth(30)
        edit_button.clicked.connect(
            lambda _checked=False: self.edit_requested.emit(self.task_id)
        )
        row.addWidget(edit_button)

        remove_button = QPushButton("✕")
        remove_button.setObjectName("removeButton")
        remove_button.setToolTip("Remove task")
        remove_button.setFixedWidth(30)
        remove_button.clicked.connect(
            lambda _checked=False: self.remove_requested.emit(self.task_id)
        )
        row.addWidget(remove_button)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.fit_height()

    def fit_height(self) -> None:
        """Make the row tall enough for its wrapped title and details at this width."""
        needed = self.layout().heightForWidth(self.width())
        if needed > 0 and needed != self.minimumHeight():
            self.setMinimumHeight(needed)

    def update_time_left(self, task: dict) -> None:
        text, overdue = time_left_text(task)
        self.time_left.setText(text)
        if self.isVisible():
            self.fit_height()
        if self.time_left.property("overdue") != overdue:
            # Re-polish so the [overdue="true"] style rule is re-evaluated.
            self.time_left.setProperty("overdue", overdue)
            self.time_left.style().unpolish(self.time_left)
            self.time_left.style().polish(self.time_left)
