"""Builds the Tasks, Calendar and Settings pages and switches between them."""
from __future__ import annotations


from PySide6.QtCore import QDateTime, QTime, Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QCalendarWidget,
    QCheckBox,
    QComboBox,
    QDateTimeEdit,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from .constants import (
    CALENDAR_PAGE,
    DEFAULT_END_TIME,
    DEFAULT_TASK_MINUTES,
    KIND_COUNTDOWN,
    KIND_DATE,
    KIND_TIME,
    KIND_WEEKLY,
    REMINDER_OPTIONS,
    SETTINGS_PAGE,
    TASKS_PAGE,
    TASK_KINDS,
    TEMPERAMENT_MESSAGES,
    WEEKDAY_NAMES,
)
from .widgets import TaskRow


class PagesMixin:
    """Builds the Tasks, Calendar and Settings pages and switches between them. Mixed into PetWidget."""

    def build_tasks_page(self) -> QWidget:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(9)

        # Reads "Edit task" while a task is loaded into the form.
        self.tasks_heading = self.section_label("Today's tasks")
        page_layout.addWidget(self.tasks_heading)
        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("What do you want to do?")
        self.task_input.returnPressed.connect(self.add_task)
        page_layout.addWidget(self.task_input)

        # Pick how the deadline is set: a countdown, a time of day, or a date.
        kind_row = QHBoxLayout()
        kind_row.setSpacing(6)
        self.kind_buttons = QButtonGroup(self)
        self.kind_buttons.setExclusive(True)
        kind_options = (
            (KIND_COUNTDOWN, "Countdown", "Finish within a set number of minutes. Repeats daily."),
            (KIND_TIME, "End by", "Finish by a time of day, e.g. 11:55 PM. Repeats daily."),
            (KIND_DATE, "Date", "A one-off task due on a date, even days away."),
            (KIND_WEEKLY, "Weekly", "Repeats on the weekdays you pick, finishing by a set time."),
        )
        for index, (_kind, label, tip) in enumerate(kind_options):
            button = QPushButton(label)
            button.setObjectName("segment")
            button.setCheckable(True)
            button.setToolTip(tip)
            self.kind_buttons.addButton(button, index)
            kind_row.addWidget(button, 1)
        self.kind_buttons.idToggled.connect(self.on_kind_toggled)
        page_layout.addLayout(kind_row)

        # Weekday toggles, only shown for weekly tasks.
        self.weekday_row = QWidget()
        weekday_layout = QHBoxLayout(self.weekday_row)
        weekday_layout.setContentsMargins(0, 0, 0, 0)
        weekday_layout.setSpacing(4)
        self.weekday_buttons: list[QPushButton] = []
        for index, name in enumerate(WEEKDAY_NAMES):
            button = QPushButton(name[:2])
            button.setObjectName("segment")
            button.setCheckable(True)
            button.setToolTip(name)
            button.setMinimumWidth(0)
            weekday_layout.addWidget(button, 1)
            self.weekday_buttons.append(button)
        self.weekday_row.setVisible(False)
        page_layout.addWidget(self.weekday_row)

        add_row = QHBoxLayout()
        self.deadline_inputs = QStackedWidget()

        self.duration_input = QSpinBox()
        self.duration_input.setRange(5, 24 * 60)
        self.duration_input.setSingleStep(5)
        self.duration_input.setValue(DEFAULT_TASK_MINUTES)
        self.duration_input.setSuffix(" min")
        self.duration_input.setToolTip("How long you have to finish this task")
        self.deadline_inputs.addWidget(self.duration_input)

        self.end_time_input = QTimeEdit(QTime.fromString(DEFAULT_END_TIME, "HH:mm"))
        self.end_time_input.setDisplayFormat("h:mm AP")
        self.end_time_input.setToolTip("Finish by this time (tomorrow if it has already passed)")
        self.deadline_inputs.addWidget(self.end_time_input)

        self.due_date_input = QDateTimeEdit()
        self.due_date_input.setCalendarPopup(True)
        self.due_date_input.setDisplayFormat("ddd d MMM, h:mm AP")
        self.due_date_input.setToolTip("Pick the day and time this task is due")
        self.reset_due_date_input()
        self.deadline_inputs.addWidget(self.due_date_input)

        add_row.addWidget(self.deadline_inputs, 1)
        # "Add" doubles as "Save" while editing; Cancel only shows then.
        self.add_button = QPushButton("Add")
        self.add_button.clicked.connect(self.add_task)
        add_row.addWidget(self.add_button)
        self.cancel_edit_button = QPushButton("Cancel")
        self.cancel_edit_button.setObjectName("secondaryButton")
        self.cancel_edit_button.clicked.connect(self.end_edit)
        self.cancel_edit_button.setVisible(False)
        add_row.addWidget(self.cancel_edit_button)
        page_layout.addLayout(add_row)
        self.kind_buttons.button(0).setChecked(True)

        self.task_list = QWidget()
        self.task_list_layout = QVBoxLayout(self.task_list)
        self.task_list_layout.setContentsMargins(0, 0, 0, 0)
        self.task_list_layout.setSpacing(6)
        self.task_rows: dict[str, TaskRow] = {}
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # The list grows and shrinks with the window instead of a fixed height.
        self.scroll.setMinimumHeight(90)
        self.scroll.setWidget(self.task_list)
        page_layout.addWidget(self.scroll, 1)

        nav_row = QHBoxLayout()
        calendar_button = QPushButton("\U0001F4C5  Calendar")
        calendar_button.setObjectName("secondaryButton")
        calendar_button.clicked.connect(lambda _checked=False: self.show_page(CALENDAR_PAGE))
        nav_row.addWidget(calendar_button, 1)
        settings_button = QPushButton("⚙  Settings")
        settings_button.setObjectName("secondaryButton")
        settings_button.clicked.connect(lambda _checked=False: self.show_page(SETTINGS_PAGE))
        nav_row.addWidget(settings_button, 1)
        page_layout.addLayout(nav_row)
        return page

    def build_calendar_page(self) -> QWidget:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(6)

        header = QHBoxLayout()
        header.addWidget(self.section_label("Calendar"))
        header.addStretch()
        back_button = QPushButton("Back")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(lambda _checked=False: self.show_page(TASKS_PAGE))
        header.addWidget(back_button)
        page_layout.addLayout(header)

        # Days with a dated task due are highlighted; pick one to see its tasks.
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(False)
        self.calendar.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader
        )
        self.calendar.setHorizontalHeaderFormat(
            QCalendarWidget.HorizontalHeaderFormat.ShortDayNames
        )
        self.calendar.setMinimumHeight(190)
        self.calendar.selectionChanged.connect(self.on_calendar_selection)
        page_layout.addWidget(self.calendar)

        self.calendar_day_label = QLabel()
        self.calendar_day_label.setStyleSheet("font-weight: 700;")
        page_layout.addWidget(self.calendar_day_label)

        self.calendar_day_list = QWidget()
        self.calendar_day_layout = QVBoxLayout(self.calendar_day_list)
        self.calendar_day_layout.setContentsMargins(0, 0, 0, 0)
        self.calendar_day_layout.setSpacing(6)
        self.calendar_rows: dict[str, TaskRow] = {}
        day_scroll = QScrollArea()
        day_scroll.setWidgetResizable(True)
        day_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        day_scroll.setMinimumHeight(60)
        day_scroll.setWidget(self.calendar_day_list)
        page_layout.addWidget(day_scroll, 1)

        self.add_on_day_button = QPushButton("Add a task on this day")
        self.add_on_day_button.clicked.connect(self.start_task_on_selected_day)
        page_layout.addWidget(self.add_on_day_button)
        return page

    def build_settings_page(self) -> QWidget:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(6)

        header = QHBoxLayout()
        header.addWidget(self.section_label("Settings"))
        header.addStretch()
        back_button = QPushButton("Back")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(lambda _checked=False: self.show_page(TASKS_PAGE))
        header.addWidget(back_button)
        page_layout.addLayout(header)

        page_layout.addWidget(self.field_label("Dog's name"))
        self.name_input = QLineEdit(self.state["name"])
        self.name_input.setPlaceholderText("Dog's name")
        self.name_input.setMaxLength(24)
        self.name_input.editingFinished.connect(self.save_name)
        page_layout.addWidget(self.name_input)

        page_layout.addWidget(self.field_label("Dog's temperament"))
        self.temperament = QComboBox()
        self.temperament.addItems(list(TEMPERAMENT_MESSAGES))
        self.temperament.setCurrentText(self.state["temperament"])
        self.temperament.currentTextChanged.connect(self.save_temperament)
        page_layout.addWidget(self.temperament)

        page_layout.addWidget(self.field_label("Dog's icon"))
        self.dog_style = QComboBox()
        self.dog_style.addItem("\U0001F436  Classic dog", "\U0001F436")
        self.dog_style.addItem("\U0001F415  Dog", "\U0001F415")
        self.dog_style.addItem("\U0001F429  Poodle", "\U0001F429")
        self.dog_style.addItem("\U0001F9AE  Guide dog", "\U0001F9AE")
        style_index = self.dog_style.findData(self.state["dog_style"])
        self.dog_style.setCurrentIndex(max(style_index, 0))
        self.dog_style.currentIndexChanged.connect(self.save_dog_style)
        page_layout.addWidget(self.dog_style)

        page_layout.addWidget(self.field_label("Task reminders"))
        self.reminder_choice = QComboBox()
        for minutes, label in REMINDER_OPTIONS:
            self.reminder_choice.addItem(label, minutes)
        self.reminder_choice.setToolTip(
            "Windows notifications before a task is due, and when it becomes overdue."
        )
        reminder_index = self.reminder_choice.findData(self.state["reminder_minutes"])
        self.reminder_choice.setCurrentIndex(max(reminder_index, 0))
        self.reminder_choice.currentIndexChanged.connect(self.save_reminder_setting)
        page_layout.addWidget(self.reminder_choice)

        self.startup_toggle = QCheckBox("Auto-start with Windows")
        self.startup_toggle.setVisible(self.is_packaged_windows())
        self.startup_toggle.setChecked(bool(self.state.get("start_with_windows", True)))
        self.startup_toggle.toggled.connect(self.save_startup_setting)
        page_layout.addSpacing(4)
        page_layout.addWidget(self.startup_toggle)

        page_layout.addStretch(1)
        return page

    def show_page(self, index: int) -> None:
        if index == CALENDAR_PAGE:
            self.render_calendar_day()
        self.pages.setCurrentIndex(index)

    def on_kind_toggled(self, index: int, checked: bool) -> None:
        if not checked:
            return
        kind = TASK_KINDS[index]
        # Weekly tasks reuse the "end by" time box, plus the weekday toggles.
        input_index = TASK_KINDS.index(KIND_TIME) if kind == KIND_WEEKLY else index
        self.deadline_inputs.setCurrentIndex(input_index)
        self.weekday_row.setVisible(kind == KIND_WEEKLY)

    def selected_weekdays(self) -> list[int]:
        return [day for day, button in enumerate(self.weekday_buttons) if button.isChecked()]

    def selected_kind(self) -> str:
        return TASK_KINDS[max(0, self.kind_buttons.checkedId())]

    def reset_due_date_input(self) -> None:
        """Default the date picker to tomorrow at 5 PM, and forbid past times."""
        now = QDateTime.currentDateTime()
        self.due_date_input.setMinimumDateTime(now)
        self.due_date_input.setDateTime(QDateTime(now.date().addDays(1), QTime(17, 0)))

    def start_task_on_selected_day(self) -> None:
        """Jump to the add form with 'Due date' picked and the calendar's day filled in."""
        selected = self.calendar.selectedDate()
        self.due_date_input.setMinimumDateTime(QDateTime.currentDateTime())
        time_of_day = self.due_date_input.time()
        self.due_date_input.setDateTime(QDateTime(selected, time_of_day))
        self.kind_buttons.button(TASK_KINDS.index(KIND_DATE)).setChecked(True)
        self.show_page(TASKS_PAGE)
        self.task_input.setFocus()

    @staticmethod
    def section_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet("font-weight: 700; margin-top: 3px;")
        return label

    @staticmethod
    def field_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("status")
        return label

    @staticmethod
    def note_label(text: str, object_name: str = "status") -> QLabel:
        label = QLabel(text)
        label.setObjectName(object_name)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        return label
