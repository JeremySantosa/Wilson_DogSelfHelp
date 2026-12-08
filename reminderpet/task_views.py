"""Draws the task list and the calendar day view."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from PySide6.QtCore import QDate
from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import QWidget

from .constants import KIND_WEEKLY
from .deadlines import clock_text, task_due
from .theme import THEMES
from .widgets import TaskRow


class TaskViewsMixin:
    """Draws the task list and the calendar day view. Mixed into PetWidget."""

    @staticmethod
    def clear_layout(layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                # Hide now so old rows never flash behind new ones before deletion.
                item.widget().hide()
                item.widget().deleteLater()

    def make_task_row(self, task: dict, parent: QWidget) -> TaskRow:
        # A weekly task can't be ticked off before its day; it would just reset.
        can_complete = task.get("kind") != KIND_WEEKLY or self.is_today_task(task)
        row = TaskRow(task, parent, can_complete)
        row.complete_requested.connect(self.confirm_task)
        row.edit_requested.connect(self.begin_edit)
        row.remove_requested.connect(self.remove_task)
        return row

    def render_tasks(self) -> None:
        self.clear_layout(self.task_list_layout)
        self.task_rows = {}

        today = self.today_tasks()
        upcoming = sorted(
            (task for task in self.state["tasks"] if not self.is_today_task(task)),
            key=lambda task: task["due_at"],
        )
        if not today:
            self.task_list_layout.addWidget(
                self.note_label("Add a task to start today's list.")
            )
        for task in today:
            row = self.make_task_row(task, self.task_list)
            self.task_list_layout.addWidget(row)
            self.task_rows[task["id"]] = row
        if upcoming:
            self.task_list_layout.addWidget(self.note_label("UPCOMING", "sectionNote"))
            for task in upcoming:
                row = self.make_task_row(task, self.task_list)
                self.task_list_layout.addWidget(row)
                self.task_rows[task["id"]] = row
        self.task_list_layout.addStretch(1)

        self.refresh_calendar_marks()
        self.render_calendar_day()

    def refresh_calendar_marks(self) -> None:
        """Highlight days with dated tasks: accent if any are unfinished, green if all done."""
        palette = THEMES[self.state["theme"]]
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())  # clears every mark
        days: dict[date, bool] = {}
        for task in self.dated_tasks():
            day = task_due(task).date()
            days[day] = days.get(day, False) or not task.get("done")
        for day, has_pending in days.items():
            mark = QTextCharFormat()
            mark.setFontWeight(700)
            mark.setBackground(QColor(palette["accent"] if has_pending else palette["good"]))
            mark.setForeground(QColor(palette["accent_text"]))
            self.calendar.setDateTextFormat(QDate(day.year, day.month, day.day), mark)
        # Paint the selected day ourselves (inverted colours) so it always shows,
        # even when the calendar's own selection highlight isn't drawn.
        selected = QTextCharFormat()
        selected.setFontWeight(700)
        selected.setBackground(QColor(palette["text"]))
        selected.setForeground(QColor(palette["card"]))
        self.calendar.setDateTextFormat(self.calendar.selectedDate(), selected)

    def on_calendar_selection(self) -> None:
        self.refresh_calendar_marks()
        self.render_calendar_day()

    def render_calendar_day(self) -> None:
        self.clear_layout(self.calendar_day_layout)
        self.calendar_rows = {}
        day = self.calendar.selectedDate().toPython()
        today = date.today()
        if day == today:
            title = "Due today"
        elif day == today + timedelta(days=1):
            title = "Due tomorrow"
        else:
            title = "Due " + day.strftime("%A %d %B").replace(" 0", " ")
        self.calendar_day_label.setText(title)

        tasks = [task for task in self.dated_tasks() if task_due(task).date() == day]
        weekly = [
            task for task in self.state["tasks"]
            if task.get("kind") == KIND_WEEKLY and day.weekday() in task["weekdays"]
        ]
        if not tasks and not weekly:
            self.calendar_day_layout.addWidget(
                self.note_label("Nothing scheduled this day. Countdown and "
                                "end-by tasks repeat daily on the main list.")
            )
        for task in tasks:
            row = self.make_task_row(task, self.calendar_day_list)
            self.calendar_day_layout.addWidget(row)
            self.calendar_rows[task["id"]] = row
        for task in weekly:
            if task_due(task).date() == day:
                # This is the task's current occurrence, so it can be completed here.
                row = self.make_task_row(task, self.calendar_day_list)
                self.calendar_day_layout.addWidget(row)
                self.calendar_rows[task["id"]] = row
            else:
                clock = clock_text(datetime.strptime(task["end_time"], "%H:%M"))
                self.calendar_day_layout.addWidget(self.note_label(
                    f"↻  {task['title']}: weekly, by {clock}"
                ))
        self.calendar_day_layout.addStretch(1)
        self.add_on_day_button.setEnabled(day >= today)

    def update_time_left_labels(self) -> None:
        for task in self.state["tasks"]:
            for rows in (self.task_rows, self.calendar_rows):
                row = rows.get(task["id"])
                if row is not None:
                    row.update_time_left(task)
