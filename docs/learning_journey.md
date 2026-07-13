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

---

## ☁️ Cloud & AI Integration Engineering Hurdles

Integrating AI models securely and handling the quirks of public cloud service providers presented several technical hurdles:

### Gotcha 1: AWS Bedrock Model End of Life (EOL)
* **The Problem**: Public cloud foundation models follow a lifecycle. Our initial model (`amazon.titan-text-express-v1`) was retired by AWS in the target region (`us-east-1`), throwing `ResourceNotFoundException`.
* **The Solution**:
  1. We refactored `server/ai_generator.py` to use the **AWS Bedrock Converse API** (`converse`), a unified API that handles message structure for all models natively.
  2. We switched to the newer Amazon Nova model family (`amazon.nova-micro-v1:0`).

### Gotcha 2: Sandbox AWS Account Token Quotas
* **The Problem**: New or sandbox AWS accounts default to a daily token limit of **0** for newer foundation models (e.g. Amazon Nova), throwing `ThrottlingException: Too many tokens per day` even on a single-sentence hello prompt.
* **The Solution**: We built a fallback system that uses the **Google Gemini API** (`gemini-3.1-flash-lite` model) when a `GEMINI_API_KEY` environment variable is defined in the Lambda function.

### Gotcha 3: Google Gemini API Endpoint Deprecation
* **The Problem**: Legacy and mid-range Gemini endpoints like `gemini-1.5-flash` and `gemini-2.5-flash` returned `404: Not Found` or `No longer available to new users` when invoked using a newly created Google AI Studio API key.
* **The Solution**: We queried Google's model list programmatically and updated the client to target the active model **`gemini-3.1-flash-lite`** which successfully executes requests without regional throttling.

### Gotcha 4: Terraform State Drift & Secret Environment Variables
* **The Problem**: Adding `GEMINI_API_KEY` manually via the AWS Lambda Web Console caused state drift. The subsequent `terraform apply` using a cached `tfplan` failed with `Error: Saved plan is stale`.
* **The Solution**:
  1. We declared `gemini_api_key` in `server/infra/variables.tf` as a `sensitive` variable.
  2. We configured a local [terraform.tfvars](file:///home/cheshire/GoalMate/server/infra/terraform.tfvars) file (which is git-ignored) to manage secrets locally.
  3. We updated `main.tf` to inject the variable directly into the Lambda configuration map, keeping Terraform state synchronized.

