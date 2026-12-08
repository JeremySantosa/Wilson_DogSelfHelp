"""Settings, sizes, task kinds and the dog's lines, shared across ReminderPet."""
from __future__ import annotations

# The app's name: window titles, the tray menu, the exe, the settings folder,
# the Windows startup entry and the single-instance lock all use it.
APP_NAME = "ReminderPet"
# The dog's name until the user picks one in Settings.
DEFAULT_DOG_NAME = "Wilson"
# What the app was called before; used once to carry settings and startup over.
LEGACY_APP_ID = "WilsonDogSelfHelp"
LEGACY_APP_NAME = "Wilson"

MOOD_DECAY_PER_HOUR = 2.0
DEFAULT_TASK_MINUTES = 60
MIN_WIDTH = 340
DEFAULT_WIDTH = 390
DEFAULT_HEIGHT = 620
TASKS_PAGE = 0
SETTINGS_PAGE = 1
CALENDAR_PAGE = 2
DEFAULT_END_TIME = "23:55"

# How a task's deadline is set. Countdown and "end by" tasks repeat every day;
# dated tasks happen once and can be days away.
KIND_COUNTDOWN = "countdown"
KIND_TIME = "time"
KIND_DATE = "date"
KIND_WEEKLY = "weekly"
TASK_KINDS = (KIND_COUNTDOWN, KIND_TIME, KIND_DATE, KIND_WEEKLY)
# Kinds whose due time is a fixed moment, so they can sit under "Upcoming".
SCHEDULED_KINDS = (KIND_DATE, KIND_WEEKLY)
WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Reminder choices in Settings: minutes before the due time to send a heads-up.
# Every option except "Off" also sends a notification once a task becomes overdue.
REMINDER_OFF = -1
REMINDER_OPTIONS = (
    (REMINDER_OFF, "Off"),
    (0, "Only when overdue"),
    (5, "5 min before"),
    (15, "15 min before"),
    (30, "30 min before"),
    (60, "1 hour before"),
)
DEFAULT_REMINDER_MINUTES = 15
UNDO_SECONDS = 8

LANDSCAPE_RATIO = 1.2  # Wider than this (width / height) switches to the side-by-side layout.
QWIDGETSIZE_MAX = 16777215

TEMPERAMENT_MESSAGES = {
    "Kind": {
        "idle": "One step at a time. I believe in you.",
        "progress": "Nice progress! Keep going at your own pace.",
        "done": "You did it! I'm proud of you.",
    },
    "Sassy": {
        "idle": "The task list is not going to do itself, you know.",
        "progress": "Look at you, being all responsible.",
        "done": "Fine, that was pretty impressive.",
    },
}

# Notification wording, in the dog's voice. {task} is a task name (or a short list),
# {verb} is "is"/"are", {lead} is e.g. "15 minutes".
REMINDER_MESSAGES = {
    "Kind": {
        "soon": "Gentle reminder: {task} {verb} due in {lead}.",
        "overdue": "{task} {verb} overdue. That's okay, you can still do it.",
    },
    "Sassy": {
        "soon": "Tick tock. {task} {verb} due in {lead}.",
        "overdue": "{task} {verb} overdue. Just saying.",
    },
}
