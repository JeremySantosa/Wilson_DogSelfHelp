# Author
Jeremy William Santosa

# ReminderPet

ReminderPet is a self-care Windows widget that gamifies completion of user-set tasks into a pet caring experience. Your dog is called Wilson until you rename it in Settings.

## Run on Windows

Install dependencies once:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the widget whenever you like:

```powershell
.\.venv\Scripts\python.exe app.py
```

Run these commands from the repository folder. The widget stays above other windows and can be dragged by its title bar. It hides itself while another app fills the screen (such as a fullscreen game) and comes back when you return to the desktop or a normal window.

## Build the Windows app

Build the windowed, one-folder app (the existing `.build-venv` must have the packages in `requirements-build.txt`):

```powershell
.\build.ps1
```

The builder does not install packages or use the system temporary directory. Build intermediates, PyInstaller's cache, and the log stay under this repository's `build\` folder. The executable and its support files are created under `dist\ReminderPet\`; keep that whole folder together. This one-folder build avoids PyInstaller's one-file runtime extraction to a temporary folder. Run the executable once to enable launch when you sign in to Windows. The packaged app has a **Auto-start with Windows** setting you can turn off. Running `app.py` during development does not change startup settings.

Close the running executable before rebuilding. Persistent build intermediates and the PyInstaller log stay under `build\`; the detailed log is `build\pyinstaller-output.log`.

ReminderPet uses a per-user Windows startup entry and a Windows mutex for single-instance behavior. It doesn't create a lock file.

ReminderPet used to be called Wilson (WilsonDogSelfHelp). On its first run it copies your tasks and settings over from the old Wilson settings folder, and it replaces the old Windows startup entry with its own.

## Code layout

`app.py` only starts ReminderPet. The app lives in the `reminderpet/` folder:

| File | What it holds |
| --- | --- |
| `pet_widget.py` | The main window: layout, theme, sizing, landscape/portrait, closing to the tray |
| `pages.py` | Builds the Tasks, Calendar and Settings pages |
| `task_actions.py` | Adding, editing, completing and removing tasks, and Undo |
| `task_views.py` | Draws the task list and the calendar's day view |
| `storage.py` | Loading and saving `state.json`, the daily reset, and mood |
| `tray.py` | Tray icon and due/overdue notifications |
| `settings.py` | Saving Settings choices, including Windows startup |
| `deadlines.py` | Due-time maths and "how long is left" text |
| `widgets.py` | The draggable title bar and the task row |
| `theme.py` | Light/dark colours and the stylesheet |
| `constants.py` | Task kinds, sizes, reminder options, the dog's lines |
| `winplatform.py` | Windows helpers: single instance, fullscreen detection |

`PetWidget` combines one class from each of `pages.py`, `task_actions.py`, `task_views.py`, `storage.py`, `tray.py` and `settings.py`, so a method can still call any other with `self.`. `build.ps1` needs no changes: PyInstaller follows the imports from `app.py` and bundles the whole folder.

## Prototype features

- Add your own tasks and choose how each one's deadline works:
  - **Countdown**: finish within a set number of minutes. Repeats daily.
  - **End by**: finish by a time of day, e.g. 11:55 PM. Repeats daily.
  - **Date**: a one-off task due on a chosen date and time, picked from a calendar. It can be days away.
  - **Weekly**: repeats on the weekdays you pick (e.g. Mon, Wed, Thu, Sat), finishing by a set time each of those days.

  Each task shows how long is left and is flagged as overdue once time runs out.
- Dated tasks, and weekly tasks on their off days, appear under **Upcoming** until their day arrives. A weekly task can only be completed on one of its days. The **Calendar** page highlights days with dated tasks, lists everything scheduled for the selected day (including weekly tasks), and can start a new task on that day.
- Confirm a task before it is marked complete. Completed tasks are crossed out and cannot be completed again that day.
- The dog's mood slowly fades during the day. Finishing tasks raises it; finishing all tasks sets it to 100% until the next day.
- Open **Settings** (below the task list) to choose the dog's name, temperament, and icon, and the Windows sign-in startup option.
- Resize the widget by dragging its bottom-right corner; the size is remembered. Make it wider than it is tall and it switches to a landscape layout, with the dog and mood in a column beside the tasks.
- Remove a task with the red ✕ next to it, or edit it with ✎. Editing loads the task into the form above the list; change anything and press **Save**, or **Cancel**. Changing only the name keeps the task's current deadline.
- After completing, removing or editing a task, an **Undo** bar appears for a few seconds (Ctrl+Z also works).
- ReminderPet sits in the system tray and sends Windows notifications when a task is about to be due and when it becomes overdue. Choose how early (or turn them off) under **Settings → Task reminders**. Click the tray icon or a notification to bring it back.
- Closing the widget with × only hides it: ReminderPet keeps running in the system tray (like Discord), so reminders and the mood clock continue. Bring it back by clicking the tray icon or launching ReminderPet again. To exit completely, right-click the tray icon and choose **Quit ReminderPet**.
- Minimize the widget down to its title bar with the – button, and expand it again with +.
- Switch between light and dark mode with the ☾ / ☀ button.
- Settings, tasks, time limits, and mood are saved locally. Task completion, task countdowns, and mood reset each new day.

The temperament choices currently use placeholder lines. Custom sprite art and richer dialogue can be added later.
