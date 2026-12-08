"""Start ReminderPet: python app.py (or the packaged ReminderPet.exe)."""
from __future__ import annotations

import sys

from PySide6.QtNetwork import QLocalServer
from PySide6.QtWidgets import QApplication, QMessageBox

from reminderpet.constants import APP_NAME
from reminderpet.pet_widget import PetWidget
from reminderpet.winplatform import (
    acquire_instance_mutex,
    ask_running_instance_to_show,
    instance_channel_name,
)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Tool windows should remain open when a child dialog closes.
    app.setQuitOnLastWindowClosed(False)
    # Together these decide the settings folder: %APPDATA%\ReminderPet\ReminderPet.
    app.setOrganizationName(APP_NAME)
    app.setApplicationName(APP_NAME)

    instance_mutex = acquire_instance_mutex()
    if instance_mutex is None:
        # ReminderPet may just be hidden in the tray: ask it to come back instead of complaining.
        if ask_running_instance_to_show():
            sys.exit(0)
        notice = QMessageBox()
        notice.setWindowTitle(f"{APP_NAME} is already running")
        notice.setText(f"Only one copy of {APP_NAME} can run at a time.")
        notice.setStyleSheet("""
            QMessageBox { background: #fffaf0; color: #332d27; }
            QMessageBox QLabel { background: transparent; color: #332d27; }
            QMessageBox QPushButton { background: #e9a86c; color: #30251c;
                                     min-width: 78px; padding: 7px 10px; }
        """)
        notice.exec()
        sys.exit(0)

    widget = PetWidget()
    widget.move(80, 100)
    widget.show()

    # A second launch (e.g. double-clicking the exe again) brings this window back.
    instance_server = QLocalServer()
    QLocalServer.removeServer(instance_channel_name())
    instance_server.listen(instance_channel_name())

    def on_second_launch() -> None:
        while instance_server.hasPendingConnections():
            instance_server.nextPendingConnection().deleteLater()
        widget.show_from_tray()

    instance_server.newConnection.connect(on_second_launch)
    # Windows shutdown / sign-out ends the app without pressing ×; save first.
    app.aboutToQuit.connect(widget.save_before_exit)
    sys.exit(app.exec())
