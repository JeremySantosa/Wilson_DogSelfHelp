"""Light/dark colour palettes, the Qt stylesheet, and the emoji tray icon."""
from __future__ import annotations


from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon, QPainter, QPixmap


def emoji_icon(emoji: str) -> QIcon:
    """Draw the dog emoji into an icon for the tray and notifications."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    font = QFont("Segoe UI Emoji")
    font.setPixelSize(52)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, emoji)
    painter.end()
    return QIcon(pixmap)


# Colour palettes for the light and dark themes.
THEMES = {
    "light": {
        "card": "#fffaf0", "border": "#eadfca", "text": "#332d27",
        "muted": "#66594c", "faint": "#76695d", "input": "#fffdf8",
        "input_border": "#ded2c2", "popup_border": "#cbbba6",
        "accent": "#e9a86c", "accent_hover": "#f0b77f", "accent_text": "#30251c",
        "secondary": "#eee7dc", "secondary_text": "#30251c",
        "disabled": "#ded7cc", "disabled_text": "#756e64",
        "track": "#eee7dc", "good": "#91b887", "overdue": "#c0503a",
    },
    "dark": {
        "card": "#2a2521", "border": "#3e3630", "text": "#f2eadf",
        "muted": "#c8bbab", "faint": "#a89b8c", "input": "#352f2a",
        "input_border": "#4b423a", "popup_border": "#5a5047",
        "accent": "#e9a86c", "accent_hover": "#f0b77f", "accent_text": "#30251c",
        "secondary": "#443b34", "secondary_text": "#f2eadf",
        "disabled": "#3e3630", "disabled_text": "#8a7f74",
        "track": "#443b34", "good": "#91b887", "overdue": "#ef8a73",
    },
}


def build_stylesheet(p: dict) -> str:
    return f"""
        QFrame#card {{ background: {p['card']}; border: 1px solid {p['border']};
                      border-radius: 18px; }}
        QLabel {{ color: {p['text']}; }}
        QLabel#pet {{ font-size: 52px; }}
        QLabel#status {{ color: {p['muted']}; }}
        QLabel#timeLeft {{ color: {p['faint']}; font-size: 11px; }}
        QLabel#timeLeft[overdue="true"] {{ color: {p['overdue']}; font-weight: 700; }}
        QLineEdit, QComboBox, QAbstractSpinBox {{
            background: {p['input']}; border: 1px solid {p['input_border']};
            border-radius: 7px; padding: 6px; color: {p['text']};
        }}
        QLabel#sectionNote {{ color: {p['faint']}; font-size: 11px; font-weight: 700;
                             margin-top: 4px; }}
        QPushButton#segment {{ background: {p['secondary']}; color: {p['secondary_text']};
                              padding: 6px 8px; }}
        QPushButton#segment:hover:!checked {{ background: {p['border']}; }}
        QPushButton#segment:checked {{ background: {p['accent']}; color: {p['accent_text']};
                                      font-weight: 700; }}
        QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {p['card']}; }}
        QCalendarWidget QToolButton {{ color: {p['text']}; background: transparent;
                                      border: 0; padding: 4px 6px; font-weight: 700; }}
        QCalendarWidget QToolButton:hover {{ background: {p['secondary']};
                                            border-radius: 6px; }}
        QCalendarWidget QToolButton::menu-indicator {{ image: none; }}
        QCalendarWidget QMenu {{ background: {p['input']}; color: {p['text']}; }}
        QCalendarWidget QSpinBox {{ padding: 2px; }}
        QCalendarWidget QAbstractItemView {{
            background: {p['input']}; color: {p['text']}; outline: 0;
            selection-background-color: {p['text']}; selection-color: {p['card']};
        }}
        QCalendarWidget QAbstractItemView:disabled {{ color: {p['disabled_text']}; }}
        QComboBox QAbstractItemView {{
            background: {p['input']}; color: {p['text']};
            selection-background-color: {p['accent']};
            selection-color: {p['accent_text']}; border: 1px solid {p['popup_border']};
            outline: 0;
        }}
        QComboBox QAbstractItemView::item {{ min-height: 28px; padding: 4px 8px; }}
        QCheckBox {{ color: {p['text']}; }}
        QPushButton {{ background: {p['accent']}; color: {p['accent_text']}; border: 0;
                      border-radius: 8px; padding: 7px 10px; }}
        QPushButton:hover {{ background: {p['accent_hover']}; }}
        QPushButton:disabled {{ background: {p['disabled']}; color: {p['disabled_text']}; }}
        QPushButton#secondaryButton {{ background: {p['secondary']};
                                      color: {p['secondary_text']}; }}
        QPushButton#removeButton {{ background: {p['secondary']}; color: {p['overdue']};
                                   font-weight: 700; padding: 7px 0; }}
        QPushButton#removeButton:hover {{ background: {p['border']}; }}
        QPushButton#iconButton {{ background: {p['secondary']}; color: {p['secondary_text']};
                                 padding: 5px 0; font-family: "Segoe UI Symbol";
                                 font-size: 15px; }}
        QPushButton#iconButton:hover {{ background: {p['border']}; }}
        QFrame#undoBar {{ background: {p['input']}; border: 1px solid {p['border']};
                         border-radius: 10px; }}
        QMenu {{ background: {p['input']}; color: {p['text']};
                border: 1px solid {p['popup_border']}; padding: 4px; }}
        QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
        QMenu::item:selected {{ background: {p['accent']}; color: {p['accent_text']}; }}
        QMessageBox {{ background: {p['card']}; color: {p['text']}; }}
        QMessageBox QLabel {{ background: transparent; color: {p['text']}; }}
        QMessageBox QPushButton {{ background: {p['accent']}; color: {p['accent_text']};
                                  min-width: 78px; }}
        QMessageBox QPushButton:hover {{ background: {p['accent_hover']}; }}
        QFrame#taskRow {{ background: {p['input']}; border: 1px solid {p['border']};
                         border-radius: 10px; }}
        QProgressBar {{ background: {p['track']}; border: 0; border-radius: 6px;
                       height: 12px; text-align: center; }}
        QProgressBar::chunk {{ background: {p['good']}; border-radius: 6px; }}
        QScrollArea {{ border: 0; background: transparent; }}
        QScrollArea > QWidget > QWidget {{ background: transparent; }}
        QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px 0 2px 2px; }}
        QScrollBar::handle:vertical {{ background: {p['input_border']}; border-radius: 3px;
                                      min-height: 24px; }}
        QScrollBar::handle:vertical:hover {{ background: {p['popup_border']}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    """
