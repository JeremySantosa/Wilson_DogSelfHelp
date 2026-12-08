"""Adding, editing, completing and removing tasks, plus Undo."""
from __future__ import annotations

import copy
import uuid
from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QDateTime, QTime, QTimer, Qt
from PySide6.QtWidgets import QMessageBox

from .constants import (
    KIND_COUNTDOWN,
    KIND_DATE,
    KIND_TIME,
    KIND_WEEKLY,
    TASKS_PAGE,
    TASK_KINDS,
)
from .deadlines import next_occurrence, next_weekly_due, task_due


class TaskActionsMixin:
    """Adding, editing, completing and removing tasks, plus Undo. Mixed into PetWidget."""

    def find_task(self, task_id: str | None) -> dict | None:
        return next((task for task in self.state["tasks"] if task["id"] == task_id), None)

    def form_fields(self) -> dict | None:
        """Read the add/edit form into task fields, or None (with feedback) if it's incomplete."""
        title = self.task_input.text().strip()
        if not title:
            self.task_input.setFocus()
            return None
        kind = self.selected_kind()
        fields = {
            "title": title,
            "kind": kind,
            "duration_minutes": self.duration_input.value(),
        }
        if kind in (KIND_TIME, KIND_WEEKLY):
            fields["end_time"] = self.end_time_input.time().toString("HH:mm")
        if kind == KIND_WEEKLY:
            fields["weekdays"] = self.selected_weekdays()
            if not fields["weekdays"]:
                self.feedback.setText("Pick at least one day for a weekly task.")
                return None
        if kind == KIND_DATE:
            fields["picked_due"] = (
                self.due_date_input.dateTime().toPython().replace(second=0, microsecond=0)
            )
        return fields

    def compute_due(self, fields: dict, existing: dict | None, now: datetime) -> datetime | None:
        """Work out the due time for a new or edited task. Editing only the title
        keeps the current deadline; None (with feedback) means the time is invalid."""
        kind = fields["kind"]
        if kind == KIND_DATE:
            picked = fields["picked_due"]
            unchanged = existing is not None and existing["kind"] == KIND_DATE \
                and task_due(existing) == picked
            if picked <= now and not unchanged:
                self.feedback.setText("Pick a due time that hasn't passed yet.")
                return None
            return picked

        timing_keys = {
            KIND_COUNTDOWN: ("duration_minutes",),
            KIND_TIME: ("end_time",),
            KIND_WEEKLY: ("end_time", "weekdays"),
        }[kind]
        if existing is not None and existing["kind"] == kind and all(
            existing.get(key) == fields.get(key) for key in timing_keys
        ):
            return task_due(existing)
        if kind == KIND_COUNTDOWN:
            if existing is not None and existing["kind"] == KIND_COUNTDOWN:
                # Changing a countdown's length keeps its original start time.
                started = task_due(existing) - timedelta(minutes=existing["duration_minutes"])
                return started + timedelta(minutes=fields["duration_minutes"])
            return now + timedelta(minutes=fields["duration_minutes"])
        if kind == KIND_TIME:
            return next_occurrence(fields["end_time"], now)
        return next_weekly_due(fields["weekdays"], fields["end_time"], now)

    def add_task(self) -> None:
        """Add a new task, or save the task being edited (the form's button does both)."""
        fields = self.form_fields()
        if fields is None:
            return
        now = datetime.now()
        if self.editing_id is not None:
            self.save_edit(fields, now)
            return

        due = self.compute_due(fields, None, now)
        if due is None:
            return
        fields.pop("picked_due", None)
        kind = fields["kind"]
        task = {"id": str(uuid.uuid4()), **fields, "done": False}
        task["due_at"] = due.isoformat(timespec="seconds")

        # An old undo would wipe out this new task, so it's no longer offered.
        self.clear_undo()
        self.update_mood()
        self.state["tasks"].append(task)
        if self.is_today_task(task):
            # A new task for today means the list is no longer all done.
            self.state["mood_frozen"] = False
            self.state["mood_updated_at"] = now.isoformat()
            self.feedback.clear()
        else:
            day = due.strftime("%a %d %b").replace(" 0", " ")
            if kind == KIND_WEEKLY:
                self.feedback.setText(f"Weekly task added. Next one is {day}.")
            else:
                self.feedback.setText(f"Added to your calendar for {day}.")
            QTimer.singleShot(4000, self.feedback.clear)
        self.task_input.clear()
        self.render_tasks()
        self.refresh_view()
        self.save_state()

    def begin_edit(self, task_id: str) -> None:
        """Load a task into the add form so it can be changed and saved."""
        task = self.find_task(task_id)
        if task is None:
            return
        self.editing_id = task_id
        self.show_page(TASKS_PAGE)
        self.tasks_heading.setText("Edit task")
        self.task_input.setText(task["title"])
        self.kind_buttons.button(TASK_KINDS.index(task["kind"])).setChecked(True)
        self.duration_input.setValue(task["duration_minutes"])
        if task.get("end_time"):
            self.end_time_input.setTime(QTime.fromString(task["end_time"], "HH:mm"))
        for day, button in enumerate(self.weekday_buttons):
            button.setChecked(day in task.get("weekdays", []))
        if task["kind"] == KIND_DATE:
            due = task_due(task)
            picked = QDateTime(QDate(due.year, due.month, due.day), QTime(due.hour, due.minute))
            # An overdue dated task can keep its date; otherwise only future times are allowed.
            self.due_date_input.setMinimumDateTime(min(picked, QDateTime.currentDateTime()))
            self.due_date_input.setDateTime(picked)
        self.add_button.setText("Save")
        self.cancel_edit_button.setVisible(True)
        self.feedback.clear()
        self.task_input.setFocus()
        self.task_input.selectAll()

    def end_edit(self) -> None:
        """Leave edit mode and reset the form for adding."""
        self.editing_id = None
        self.tasks_heading.setText("Today's tasks")
        self.add_button.setText("Add")
        self.cancel_edit_button.setVisible(False)
        self.task_input.clear()
        self.reset_due_date_input()

    def save_edit(self, fields: dict, now: datetime) -> None:
        task = self.find_task(self.editing_id)
        if task is None:
            self.feedback.setText("That task no longer exists.")
            self.end_edit()
            return
        due = self.compute_due(fields, task, now)
        if due is None:
            return
        fields.pop("picked_due", None)

        snapshot = self.take_snapshot()
        self.update_mood()
        task.update(fields)
        # Drop settings that belonged to the task's old type.
        if task["kind"] not in (KIND_TIME, KIND_WEEKLY):
            task.pop("end_time", None)
        if task["kind"] != KIND_WEEKLY:
            task.pop("weekdays", None)
        task["due_at"] = due.isoformat(timespec="seconds")
        self.settle_mood_freeze()
        self.end_edit()
        self.offer_undo(f"Updated “{task['title']}”.", snapshot)
        self.render_tasks()
        self.refresh_view()
        self.save_state()

    def take_snapshot(self) -> dict:
        return {
            "tasks": copy.deepcopy(self.state["tasks"]),
            "mood": self.state["mood"],
            "mood_frozen": self.state.get("mood_frozen", False),
            "mood_updated_at": self.state["mood_updated_at"],
        }

    def offer_undo(self, message: str, snapshot: dict) -> None:
        self.undo_snapshot = snapshot
        self.feedback.clear()
        self.undo_label.setText(message)
        self.undo_bar.setVisible(True)
        self.undo_timer.start()

    def clear_undo(self) -> None:
        self.undo_snapshot = None
        self.undo_timer.stop()
        self.undo_bar.setVisible(False)

    def undo_last(self) -> None:
        if self.undo_snapshot is None:
            return
        self.state.update(self.undo_snapshot)
        self.clear_undo()
        # The task being edited may have changed or vanished, so leave edit mode.
        if self.editing_id is not None:
            self.end_edit()
        self.feedback.setText("Undone.")
        QTimer.singleShot(3000, self.feedback.clear)
        self.render_tasks()
        self.refresh_view()
        self.save_state()

    def confirm_task(self, task_id: str) -> None:
        task = next((item for item in self.state["tasks"] if item["id"] == task_id), None)
        if not task or task.get("done"):
            return

        if self.confirm_dialog is not None:
            self.confirm_dialog.raise_()
            self.confirm_dialog.activateWindow()
            return

        dialog = QMessageBox(self)
        dialog.setWindowTitle("Confirm task")
        dialog.setText(f"Have you completed this task?\n\n{task['title']}")
        dialog.setStyleSheet(self.styleSheet())
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        dialog.buttonClicked.connect(
            lambda button, active=dialog, active_task_id=task_id:
                self.handle_task_confirmation(active, active_task_id, button)
        )
        self.show_task_dialog(dialog)

    def show_task_dialog(self, dialog: QMessageBox) -> None:
        dialog.setWindowModality(Qt.WindowModality.NonModal)
        dialog.setWindowFlags(
            dialog.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
        )
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.confirm_dialog = dialog
        dialog.finished.connect(
            lambda _result, active=dialog: self.clear_confirm_dialog(active)
        )
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def show_not_yet_message(self) -> None:
        if self.confirm_dialog is not None:
            return
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Not yet")
        dialog.setText("Come back when you finish the task.")
        dialog.setStyleSheet(self.styleSheet())
        dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
        dialog.setDefaultButton(QMessageBox.StandardButton.Ok)
        self.show_task_dialog(dialog)

    def handle_task_confirmation(self, dialog, task_id: str, button) -> None:
        answer = dialog.standardButton(button)
        if answer == QMessageBox.StandardButton.No:
            self.confirm_dialog = None
            dialog.close()
            QTimer.singleShot(0, self.show_not_yet_message)
            return
        if answer == QMessageBox.StandardButton.Yes:
            dialog.close()
            self.mark_task_complete(task_id)
        elif answer == QMessageBox.StandardButton.Ok:
            dialog.close()

    def clear_confirm_dialog(self, dialog) -> None:
        if self.confirm_dialog is dialog:
            self.confirm_dialog = None

    def mark_task_complete(self, task_id: str) -> None:
        task = next((item for item in self.state["tasks"] if item["id"] == task_id), None)
        if not task or task.get("done"):
            return

        snapshot = self.take_snapshot()
        self.update_mood()
        task["done"] = True
        today = self.today_tasks()
        reward = max(5.0, 60.0 / max(1, len(today)))
        self.state["mood"] = min(100.0, float(self.state["mood"]) + reward)
        if today and all(item.get("done") for item in today):
            self.state["mood"] = 100.0
            self.state["mood_frozen"] = True

        self.offer_undo(f"Good job! “{task['title']}” is done.", snapshot)
        self.render_tasks()
        self.refresh_view()
        self.save_state()

    def remove_task(self, task_id: str) -> None:
        task = self.find_task(task_id)
        if task is None:
            return
        snapshot = self.take_snapshot()
        if task_id == self.editing_id:
            self.end_edit()
        self.update_mood()
        self.state["tasks"] = [
            item for item in self.state["tasks"] if item["id"] != task_id
        ]
        self.settle_mood_freeze()
        self.offer_undo(f"Removed “{task['title']}”.", snapshot)
        self.render_tasks()
        self.refresh_view()
        self.save_state()
