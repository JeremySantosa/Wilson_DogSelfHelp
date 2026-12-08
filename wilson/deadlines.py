"""Working out when tasks are due and describing how long is left."""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from .constants import (
    DEFAULT_TASK_MINUTES,
    KIND_COUNTDOWN,
    KIND_DATE,
    KIND_TIME,
    KIND_WEEKLY,
    WEEKDAY_NAMES,
)


def clock_text(moment: datetime) -> str:
    """Format a time as e.g. '11:55 PM' (Windows strftime has no %-I)."""
    return moment.strftime("%I:%M %p").lstrip("0")


def next_occurrence(end_time: str, now: datetime | None = None) -> datetime:
    """The next time the clock reads end_time ('HH:MM'): today, or tomorrow if it has passed."""
    now = now or datetime.now()
    due = datetime.combine(now.date(), datetime.strptime(end_time, "%H:%M").time())
    if due <= now:
        due += timedelta(days=1)
    return due


def next_weekly_due(
    weekdays: list[int], end_time: str, now: datetime | None = None,
    allow_passed_today: bool = False,
) -> datetime:
    """The next selected weekday at end_time. Today counts if the time hasn't
    passed yet, or always when allow_passed_today (used by the daily reset)."""
    now = now or datetime.now()
    clock = datetime.strptime(end_time, "%H:%M").time()
    for offset in range(8):
        day = now.date() + timedelta(days=offset)
        if day.weekday() not in weekdays:
            continue
        due = datetime.combine(day, clock)
        if offset == 0 and due <= now and not allow_passed_today:
            continue
        return due
    raise ValueError("A weekly task needs at least one weekday.")


def weekdays_text(weekdays: list[int]) -> str:
    days = sorted(set(weekdays))
    if days == list(range(7)):
        return "Every day"
    if days == list(range(5)):
        return "Weekdays"
    if days == [5, 6]:
        return "Weekends"
    return ", ".join(WEEKDAY_NAMES[day] for day in days)


def task_due(task: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(task["due_at"])
    except (KeyError, TypeError, ValueError):
        return None


def time_left_text(task: dict) -> tuple[str, bool]:
    """Return a short label describing when a task is due, and whether it is overdue."""
    if task.get("done"):
        return "Done", False
    due = task_due(task)
    if due is None:
        return "", False

    kind = task.get("kind", KIND_COUNTDOWN)
    today = date.today()
    if kind == KIND_TIME:
        when = f"By {clock_text(due)}"
        if due.date() > today:
            when += " tomorrow"
    elif kind == KIND_DATE:
        if due.date() == today:
            day = "today"
        elif due.date() == today + timedelta(days=1):
            day = "tomorrow"
        else:
            day = due.strftime("%a %d %b").replace(" 0", " ")
        when = f"Due {day}, {clock_text(due)}"
    elif kind == KIND_WEEKLY:
        when = weekdays_text(task.get("weekdays", []))
        if due.date() <= today:
            when += f" · by {clock_text(due)}"
        elif due.date() == today + timedelta(days=1):
            when += f" · tomorrow by {clock_text(due)}"
        else:
            when += f" · next {due.strftime('%a')} by {clock_text(due)}"
    else:
        when = f"{task.get('duration_minutes', DEFAULT_TASK_MINUTES)} min countdown"

    seconds = (due - datetime.now()).total_seconds()
    if seconds <= 0:
        return f"{when} · Overdue", True
    total_minutes = math.ceil(seconds / 60)
    days, remainder = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(remainder, 60)
    if days:
        left = f"{days}d {hours}h left"
    elif hours:
        left = f"{hours}h {minutes:02d}m left"
    else:
        left = f"{minutes}m left"
    return f"{when} · {left}", False
