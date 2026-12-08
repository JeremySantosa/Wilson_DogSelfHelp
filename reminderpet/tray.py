"""Tray icon, due/overdue notifications, and bringing the widget back."""
from __future__ import annotations

from datetime import datetime, timedelta

from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .constants import APP_NAME, DEFAULT_DOG_NAME, REMINDER_MESSAGES, REMINDER_OFF
from .deadlines import task_due
from .theme import emoji_icon


class TrayMixin:
    """Tray icon, due/overdue notifications, and bringing the widget back. Mixed into PetWidget."""

    def setup_tray(self) -> None:
        self.app_icon = emoji_icon(self.state["dog_style"])
        self.setWindowIcon(self.app_icon)
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.app_icon, self)
        menu = QMenu(self)
        self.tray_show_action = menu.addAction("Show", self.show_from_tray)
        menu.addSeparator()
        menu.addAction(f"Quit {APP_NAME}", self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.messageClicked.connect(self.show_from_tray)
        self.refresh_tray()
        self.tray.show()

    def refresh_tray(self) -> None:
        self.app_icon = emoji_icon(self.state["dog_style"])
        self.setWindowIcon(self.app_icon)
        if self.tray is None:
            return
        name = self.state["name"].strip() or DEFAULT_DOG_NAME
        self.tray.setIcon(self.app_icon)
        self.tray.setToolTip(name)
        self.tray_show_action.setText(f"Show {name}")

    def on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_from_tray()

    def show_from_tray(self) -> None:
        self._hidden_for_fullscreen = False
        self.show()
        self.raise_()
        self.activateWindow()

    def check_reminders(self) -> None:
        """Notify once when a task enters its reminder window, and once when it's overdue."""
        lead = self.state["reminder_minutes"]
        if lead == REMINDER_OFF:
            return
        now = datetime.now()
        window = timedelta(minutes=lead)
        soon, overdue = [], []
        changed = False
        for task in self.state["tasks"]:
            due = task_due(task)
            if due is None or task.get("done"):
                continue
            # A new due time (new task, edit, or daily reset) starts a fresh set of alerts.
            if task.get("alerted_due") != task["due_at"]:
                task["alerted_due"] = task["due_at"]
                task["alerted"] = []
                # Already inside the window when first seen (e.g. a 5-minute countdown):
                # skip the heads-up rather than firing it the moment the task is added.
                if lead and due - now <= window:
                    task["alerted"].append("soon")
                changed = True
            sent = task.setdefault("alerted", [])
            if due <= now:
                if "overdue" not in sent:
                    sent.append("overdue")
                    overdue.append(task)
                    changed = True
            elif lead and due - now <= window and "soon" not in sent:
                sent.append("soon")
                soon.append(task)
                changed = True
        if overdue:
            self.notify(overdue, "overdue")
        if soon:
            self.notify(soon, "soon")
        if changed:
            self.save_state()

    def notify(self, tasks: list[dict], stage: str) -> None:
        names = [f"“{task['title']}”" for task in tasks]
        if len(names) == 1:
            task_text = names[0]
        elif len(names) == 2:
            task_text = f"{names[0]} and {names[1]}"
        else:
            task_text = f"{names[0]}, {names[1]} and {len(names) - 2} more"
        lead = self.state["reminder_minutes"]
        lead_text = "1 hour" if lead == 60 else f"{lead} minutes"
        template = REMINDER_MESSAGES[self.state["temperament"]][stage]
        body = template.format(
            task=task_text, verb="is" if len(names) == 1 else "are", lead=lead_text
        )
        heading = self.state["name"].strip() or DEFAULT_DOG_NAME
        if self.tray is not None and QSystemTrayIcon.supportsMessages():
            self.tray.showMessage(heading, body, self.app_icon, 10_000)
        else:
            self.feedback.setText(body)
