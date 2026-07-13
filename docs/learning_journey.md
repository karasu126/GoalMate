# GoalMate Developer Log: Learning Journey & Architecture Details

This document logs the engineering decisions, technical hurdles, and key lessons encountered during the design and development of GoalMate.

---

## 🏛️ Architectural Decisions

### 1. Choice of UI Toolkit: PySide6 (Qt)
We chose PySide6 over alternative frameworks:
* **Why not Electron?** Electron requires bundling a full Chromium engine, resulting in a minimum of 150MB+ memory footprint. For a lightweight utility tool like GoalMate, native Qt handles the UI responsively with only ~35MB RAM.
* **Why not Tkinter?** Tkinter lacks modern visual primitives out-of-the-box and has limited layout engine customization. Qt's Style Sheets (QSS) allowed us to implement custom premium glassmorphism dark-theme layouts.

### 2. Remote Calls & Thread Concurrency
Network latency can cause GUI applications to lock up ("Application Not Responding"). 
* **The Problem**: A synchronous HTTP query (using `requests`) blocks Python's single thread of execution. If it runs on the main GUI thread, the Qt event loop stops, and the interface freezes.
* **The Solution**: We wrapped requests inside an `ApiWorker` subclassing `QThread`. The worker executes HTTP calls asynchronously in the background. Once the backend returns data, the thread emits Qt `Signal`s (`finished` or `failed`) which trigger handler slots on the main thread, keeping the GUI fluid and responsive.

---

## 🐧 WSLg GUI Engineering Hurdles

Developing PySide6 desktop applications inside **Windows Subsystem for Linux (WSLg)** is a useful environment but has significant window-manager quirks compared to native host OS operations.

### Gotcha 1: Ghost Daemon Processes (Missing System Tray Compositor)
* **The Problem**: WSLg's Wayland compositor does not support system tray taskbar widgets. If we call `app.setQuitOnLastWindowClosed(False)` inside WSL, closing the main window leaves the python process running invisibly in the background with no tray menu to shut it down.
* **The Solution**: We wrote a WSL environment validator check:
  ```python
  def is_wsl() -> bool:
      import os
      return "microsoft-standard" in os.uname().release.lower()
  ```
  If WSL is detected:
  * The dashboard close button acts as a clean "Exit" command rather than "Minimize to Tray".
  * `setQuitOnLastWindowClosed(True)` is enforced, preventing zombie backend daemon loops.

### Gotcha 2: X11 Window Placement Grabs (Dialog Offsets)
* **The Problem**: In WSLg, calling `dialog.move(x, y)` before `dialog.exec()` is ignored by the window manager, which forces new windows to open at the cursor position.
* **The Solution**: We implemented a single-shot timer positioning workaround:
  ```python
  from PySide6.QtCore import QTimer
  QTimer.singleShot(100, lambda: dialog.move(x, y))
  ```
  This delays the placement coordinate correction until 100ms after mapping on screen, forcing the dialog to snap to the center of the active monitor.

### Gotcha 3: Dropdown List Selection Freezes
* **The Problem**: Standard `QComboBox` drop-down popups inside WSLg sometimes lose mouse focus grabs, keeping the list popup window open even after clicking on an item.
* **The Solution**: We retrieved the combobox's list delegate viewport and linked both native selection and click events directly to `hidePopup()`:
  ```python
  self.style_input.activated.connect(lambda: self.style_input.hidePopup())
  self.style_input.view().clicked.connect(lambda index: self.style_input.hidePopup())
  ```

---

## 📦 Autostart Implementation Methods

To support boot launch cross-platform, GoalMate checks the active operating system:
* **Windows (Native)**: Accesses the registry editor via python's native `winreg` library, writing to `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`.
* **Linux / WSL**: Generates a standard `.desktop` application launcher file inside the user's home configuration path: `~/.config/autostart/goalmate.desktop`.
