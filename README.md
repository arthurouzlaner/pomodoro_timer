# Pomodoro Timer

A Windows desktop Pomodoro timer with custom work types, daily goals, a start-of-session checklist, and hooks for your own start, stop, and pause actions.

## Features

- Work sessions and breaks, with a pause button
- Built-in types: Pomodoro, IP, Rainbow, and Ten
- Custom types with their own icon, length, and daily goal
- Daily counts, with a type disabled after its goal is reached
- Optional checklist at the start of a work session, with a per-type switch
- Ongoing tasks, sounds, and a background image
- Taskbar icon and progress while a session is running

## Install

Run `PomodoroSetup.exe`. The installer adds Pomodoro Timer to the Start menu and can start it when setup finishes. Settings are stored in `%APPDATA%\Pomodoro`.

## Requirements for running from source

- Windows
- Python 3 with Tkinter
- Pillow
- pywin32

The helper modules in this repository need to be importable. From this folder, that means the repository root is on `PYTHONPATH`.

When run from source, the app reads its files from `C:\Dropbox\Python\my_packages\pomodoro` and stores settings in `C:\Dropbox\Python\python_configs\pomodoros.ini`.

## Run from source

```powershell
python pomodoro.pyw
```

## Build the installer

```powershell
pyinstaller pomodoro.spec
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" "/O$env:LOCALAPPDATA\PomodoroBuild" installer.iss
Copy-Item "$env:LOCALAPPDATA\PomodoroBuild\PomodoroSetup.exe" dist\PomodoroSetup.exe
```

The installer is written to `dist\PomodoroSetup.exe`. Inno Setup compiles it outside the Dropbox folder because Dropbox can lock the output file.

Use the gear button to change times, goals, sounds, the checklist, and the background. Start a session from a type icon. The window minimizes while the timer runs.

## Extension hooks

`pomodoro.pyw` calls registered handlers when a session starts, stops, pauses, or resumes, and when the window closes. A handler can also add a checkbox to Settings.

```python
app.add_start_handler(on_start)
app.add_stop_handler(on_stop)
app.add_pause_handler(on_pause)
app.add_resume_handler(on_resume)
app.add_close_handler(on_close)
app.add_setting_check("Example", variable)
```

If `pomodoro_local.pyw` is present beside `pomodoro.pyw`, the app loads it and calls `install(app)`. That file is optional and is not part of this repository.
