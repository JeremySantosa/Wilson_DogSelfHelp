"""Loading and saving state.json, the daily reset, and mood over time."""
from __future__ import annotations

import json
import shutil
import sys
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

from .constants import (
    DEFAULT_DOG_NAME,
    DEFAULT_HEIGHT,
    DEFAULT_REMINDER_MINUTES,
    DEFAULT_TASK_MINUTES,
    DEFAULT_WIDTH,
    KIND_COUNTDOWN,
    KIND_DATE,
    KIND_TIME,
    KIND_WEEKLY,
    LEGACY_APP_ID,
    LEGACY_APP_NAME,
    MOOD_DECAY_PER_HOUR,
    REMINDER_OPTIONS,
    SCHEDULED_KINDS,
    TASK_KINDS,
    TEMPERAMENT_MESSAGES,
)
from .deadlines import next_weekly_due, task_due
from .theme import THEMES


class StorageMixin:
    """Loading and saving state.json, the daily reset, and mood over time. Mixed into PetWidget."""

    @staticmethod
    def default_state() -> dict:
        return {
            "name": DEFAULT_DOG_NAME,
            "temperament": "Kind",
            "dog_style": "\U0001F436",
            "tasks": [],
            "day": date.today().isoformat(),
            "mood": 100.0,
            "mood_updated_at": datetime.now().isoformat(),
            "mood_frozen": False,
            "theme": "light",
            "collapsed": False,
            "size": [DEFAULT_WIDTH, DEFAULT_HEIGHT],
            "reminder_minutes": DEFAULT_REMINDER_MINUTES,
            "start_with_windows": bool(
                sys.platform == "win32" and getattr(sys, "frozen", False)
            ),
        }

    def legacy_state_path(self) -> Path:
        """Where the app saved its state before it was renamed from Wilson.
        The settings folder is <AppData>/<organisation>/<application>/."""
        app_data_root = self.state_path.parent.parent.parent
        return app_data_root / LEGACY_APP_ID / LEGACY_APP_NAME / "state.json"

    def adopt_legacy_state(self) -> None:
        """On the first run after the rename, copy the old tasks and settings over."""
        legacy = self.legacy_state_path()
        if self.state_path.exists() or not legacy.is_file():
            return
        try:
            shutil.copy2(legacy, self.state_path)
        except OSError:
            pass

    def load_state(self) -> dict:
        self.adopt_legacy_state()
        state = self.default_state()
        try:
            saved = json.loads(self.state_path.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                state.update(saved)
        except (OSError, json.JSONDecodeError, TypeError):
            pass

        if state.get("temperament") not in TEMPERAMENT_MESSAGES:
            state["temperament"] = "Kind"
        if not isinstance(state.get("name"), str) or not state["name"].strip():
            state["name"] = DEFAULT_DOG_NAME
        if state.get("dog_style") not in {
            "\U0001F436", "\U0001F415", "\U0001F429", "\U0001F9AE"
        }:
            state["dog_style"] = "\U0001F436"
        if state.get("theme") not in THEMES:
            state["theme"] = "light"
        state["collapsed"] = bool(state.get("collapsed", False))
        size = state.get("size")
        if not (
            isinstance(size, list) and len(size) == 2
            and all(isinstance(value, int) and value > 0 for value in size)
        ):
            state["size"] = [DEFAULT_WIDTH, DEFAULT_HEIGHT]
        if state.get("reminder_minutes") not in {minutes for minutes, _label in REMINDER_OPTIONS}:
            state["reminder_minutes"] = DEFAULT_REMINDER_MINUTES
        if not isinstance(state.get("tasks"), list):
            state["tasks"] = []
        state["tasks"] = [
            task for task in state["tasks"]
            if isinstance(task, dict) and task.get("title")
        ]
        for task in state["tasks"]:
            task.setdefault("id", str(uuid.uuid4()))
            task.setdefault("done", False)
            self.migrate_task_timing(task)
        try:
            state["mood"] = max(0.0, min(100.0, float(state["mood"])))
        except (TypeError, ValueError):
            state["mood"] = 100.0
        return state

    @staticmethod
    def valid_clock(value) -> bool:
        try:
            datetime.strptime(value, "%H:%M")
            return True
        except (TypeError, ValueError):
            return False

    @classmethod
    def migrate_task_timing(cls, task: dict) -> None:
        """Give every task a kind and a due time, converting older saved formats."""
        old_deadline = task.pop("deadline", None)
        if task.get("kind") not in TASK_KINDS:
            # Very old versions stored "end by" times as a bare 'HH:MM' deadline.
            if cls.valid_clock(old_deadline):
                task["kind"] = KIND_TIME
                task["end_time"] = old_deadline
            else:
                task["kind"] = KIND_COUNTDOWN
        if task["kind"] in (KIND_TIME, KIND_WEEKLY) and not cls.valid_clock(task.get("end_time")):
            task["kind"] = KIND_COUNTDOWN
        if task["kind"] == KIND_WEEKLY:
            weekdays = task.get("weekdays")
            if isinstance(weekdays, list):
                weekdays = sorted({day for day in weekdays if isinstance(day, int) and 0 <= day <= 6})
            if not weekdays:
                task["kind"] = KIND_COUNTDOWN
            else:
                task["weekdays"] = weekdays
        try:
            task["duration_minutes"] = max(1, int(task["duration_minutes"]))
        except (KeyError, TypeError, ValueError):
            task["duration_minutes"] = DEFAULT_TASK_MINUTES

        if task_due(task) is not None:
            return
        if task["kind"] == KIND_TIME:
            clock = datetime.strptime(task["end_time"], "%H:%M").time()
            due = datetime.combine(date.today(), clock)
        elif task["kind"] == KIND_WEEKLY:
            due = next_weekly_due(task["weekdays"], task["end_time"], allow_passed_today=True)
        else:
            # A dated task without a date can't be recovered; treat it as a countdown.
            task["kind"] = KIND_COUNTDOWN
            due = datetime.now() + timedelta(minutes=task["duration_minutes"])
        task["due_at"] = due.isoformat(timespec="seconds")

    @staticmethod
    def is_today_task(task: dict) -> bool:
        """Daily tasks always count for today; dated and weekly tasks only on their day."""
        if task.get("kind") not in SCHEDULED_KINDS:
            return True
        due = task_due(task)
        return due is None or due.date() <= date.today()

    def today_tasks(self) -> list[dict]:
        return [task for task in self.state["tasks"] if self.is_today_task(task)]

    def dated_tasks(self) -> list[dict]:
        tasks = [task for task in self.state["tasks"] if task.get("kind") == KIND_DATE]
        return sorted(tasks, key=lambda task: task["due_at"])

    def save_state(self) -> None:
        try:
            self.state_path.write_text(
                json.dumps(self.state, indent=2), encoding="utf-8"
            )
        except OSError:
            feedback = getattr(self, "feedback", None)
            if feedback is not None:
                feedback.setText("Couldn't save your settings on this computer.")

    def roll_over_day_if_needed(self) -> None:
        today = date.today().isoformat()
        if self.state.get("day") == today:
            return
        self.state["day"] = today
        now = datetime.now()
        kept = []
        for task in self.state["tasks"]:
            if task["kind"] == KIND_DATE:
                # Dated tasks are one-offs: drop finished ones, keep the rest as they are.
                if not task.get("done"):
                    kept.append(task)
                continue
            task["done"] = False
            # Each new day restarts countdowns, moves "end by" times to today,
            # and moves weekly tasks to today (if it's one of their days) or their next day.
            if task["kind"] == KIND_WEEKLY:
                due = next_weekly_due(
                    task["weekdays"], task["end_time"], now, allow_passed_today=True
                )
            elif task["kind"] == KIND_TIME:
                clock = datetime.strptime(task["end_time"], "%H:%M").time()
                due = datetime.combine(now.date(), clock)
            else:
                due = now + timedelta(minutes=task["duration_minutes"])
            task["due_at"] = due.isoformat(timespec="seconds")
            kept.append(task)
        self.state["tasks"] = kept
        self.state["mood"] = 100.0
        self.state["mood_frozen"] = False
        self.state["mood_updated_at"] = now.isoformat()
        self.save_state()
        if hasattr(self, "undo_bar"):
            # Undoing back past a new day would bring yesterday's state back.
            self.clear_undo()
        if hasattr(self, "task_rows"):
            self.render_tasks()

    def update_mood(self) -> None:
        if self.state.get("mood_frozen"):
            return
        now = datetime.now()
        try:
            previous = datetime.fromisoformat(self.state["mood_updated_at"])
        except (KeyError, TypeError, ValueError):
            previous = now
        elapsed_hours = max(0.0, (now - previous).total_seconds() / 3600)
        self.state["mood"] = max(
            0.0,
            float(self.state["mood"]) - elapsed_hours * MOOD_DECAY_PER_HOUR,
        )
        self.state["mood_updated_at"] = now.isoformat()

    def settle_mood_freeze(self) -> None:
        """Mood stays at 100% while all of today's tasks are done, and resumes otherwise."""
        today = self.today_tasks()
        if today and all(task.get("done") for task in today):
            self.state["mood"] = 100.0
            self.state["mood_frozen"] = True
        elif self.state.get("mood_frozen"):
            self.state["mood_frozen"] = False
            self.state["mood_updated_at"] = datetime.now().isoformat()
