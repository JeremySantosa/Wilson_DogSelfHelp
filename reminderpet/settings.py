"""Saving the Settings page choices, including Windows startup."""
from __future__ import annotations

import sys

from .constants import APP_NAME, DEFAULT_DOG_NAME, LEGACY_APP_ID


class SettingsMixin:
    """Saving the Settings page choices, including Windows startup. Mixed into PetWidget."""

    def save_name(self) -> None:
        self.state["name"] = self.name_input.text().strip() or DEFAULT_DOG_NAME
        self.name_input.setText(self.state["name"])
        self.refresh_view()
        self.refresh_tray()
        self.save_state()

    def save_reminder_setting(self) -> None:
        self.state["reminder_minutes"] = self.reminder_choice.currentData()
        self.save_state()
        self.check_reminders()

    def save_temperament(self, temperament: str) -> None:
        self.state["temperament"] = temperament
        self.refresh_view()
        self.save_state()

    def save_dog_style(self) -> None:
        self.state["dog_style"] = self.dog_style.currentData()
        self.refresh_view()
        self.refresh_tray()
        self.save_state()

    @staticmethod
    def is_packaged_windows() -> bool:
        return sys.platform == "win32" and bool(getattr(sys, "frozen", False))

    def save_startup_setting(self, enabled: bool) -> None:
        self.state["start_with_windows"] = enabled
        self.save_state()
        self.apply_startup_setting()

    def apply_startup_setting(self) -> None:
        # Development runs never modify Windows startup settings.
        if not self.is_packaged_windows():
            return
        try:
            import winreg

            run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE
            ) as key:
                # The entry from before the rename points at the old exe; drop it.
                stale = [LEGACY_APP_ID]
                if self.state.get("start_with_windows", True):
                    winreg.SetValueEx(
                        key,
                        APP_NAME,
                        0,
                        winreg.REG_SZ,
                        f'"{sys.executable}"',
                    )
                else:
                    stale.append(APP_NAME)
                for name in stale:
                    try:
                        winreg.DeleteValue(key, name)
                    except FileNotFoundError:
                        pass
        except OSError:
            self.feedback.setText(
                "Windows couldn't update the sign-in startup setting."
            )
