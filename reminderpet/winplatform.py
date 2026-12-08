"""Windows-specific helpers: single instance, and spotting fullscreen apps."""
from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

from PySide6.QtNetwork import QLocalSocket

from .constants import APP_NAME


ERROR_ALREADY_EXISTS = 183


def acquire_instance_mutex():
    """Return a held Windows mutex, or None if another instance owns it."""
    if sys.platform != "win32":
        return True

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_mutex = kernel32.CreateMutexW
    create_mutex.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    create_mutex.restype = wintypes.HANDLE
    ctypes.set_last_error(0)
    handle = create_mutex(None, True, f"Local\\{APP_NAME}")
    error_code = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(error_code)

    if error_code == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return None
    return kernel32, handle


def instance_channel_name() -> str:
    """Per-user name a second launch uses to ask the running app to show itself."""
    user = "".join(ch for ch in (Path.home().name or "user") if ch.isalnum())
    return f"{APP_NAME}-{user}"


def ask_running_instance_to_show() -> bool:
    socket = QLocalSocket()
    socket.connectToServer(instance_channel_name())
    if not socket.waitForConnected(1000):
        return False
    socket.write(b"show")
    socket.flush()
    socket.waitForBytesWritten(1000)
    socket.disconnectFromServer()
    return True


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


# Windows' desktop and wallpaper windows also cover the whole screen, so ignore them.
DESKTOP_WINDOW_CLASSES = {"Progman", "WorkerW"}


def foreground_is_fullscreen(own_hwnd: int) -> bool:
    """True when another app's window fills its whole monitor, such as a fullscreen game."""
    if sys.platform != "win32":
        return False
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.MonitorFromWindow.argtypes = (wintypes.HWND, wintypes.DWORD)
    user32.MonitorFromWindow.restype = wintypes.HMONITOR

    hwnd = user32.GetForegroundWindow()
    if not hwnd or hwnd == own_hwnd:
        return False
    class_name = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, class_name, 256)
    if class_name.value in DESKTOP_WINDOW_CLASSES:
        return False

    window = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(window)):
        return False
    monitor = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    screen = info.rcMonitor
    return (
        window.left <= screen.left and window.top <= screen.top
        and window.right >= screen.right and window.bottom >= screen.bottom
    )
