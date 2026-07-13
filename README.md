# GoalMate 🎯

> **Your AI-Powered Desktop Accountability Partner.** Set goals, log actions, and receive personalized coaching responses tailored to your accountability style.

GoalMate is a native desktop application designed to keep you focused and consistent with your goals. By bridging local desktop convenience with serverless cloud infrastructure, GoalMate pops up at your target reminder time to ask for check-ins, tracking your streaks and utilizing AI coaching models to deliver custom accountability feedback.

---

## 🌟 Vision & What the App Does

Most goal-tracking apps fail because they rely entirely on the user's manual discipline to open the app. GoalMate solves this by being **proactive**:
1. **Background Tray Daemon**: GoalMate runs quietly in your desktop's notification system tray.
2. **Proactive Check-In Popups**: At your scheduled hour, the app intercepts your workspace with a modal, stays-on-top daily check-in screen.
3. **Daily Action Logs**: Choose between completing your task (*"Start Learning"*), taking a rest day (*"Take a Break"* - streak neutral), or dropping it (*"Skip Today"* - breaks your active streak).
4. **AI Accountability Coaching**: An LLM (via Amazon Bedrock) analyses your action and responds with personalized coaching feedback based on your configured coaching style:
   * 🤝 **Friendly**: Supportive, empathetic, and encouraging.
   * 🎓 **Coach**: Guidance-focused, practical advice, and reflection-inducing.
   * ⚠️ **Strict**: Firm, direct, and sets high expectations.
   * 🎖️ **Military**: Direct, intense, disciplinary, and focused on absolute duty.
   * 🧘 **Stoic**: Calm, focused on control, logic, and self-discipline.
5. **Interactive Dashboard**: Track your current streak count, daily checklist status, and view a scrollable 30-day chronological log of your actions and coach messages.

---

## 🛠️ How It Was Built (The Development Process)

GoalMate was built using a hybrid desktop-cloud approach. Key architecture choices include:

### 1. The Desktop Front-End (PySide6 / Qt)
We chose **PySide6 (Qt for Python)** for the frontend:
* **Native Performance**: Extremely lightweight compared to Electron (which bundles a full Chromium browser and Node.js runtime).
* **Styling**: Structured using a customized dark-mode **Qt Style Sheet (QSS)** with glassmorphic elements and glowing color highlights.
* **Responsive GUI**: Network requests are offloaded to secondary threads using Qt's `QThread` and `Signal` systems, preventing the UI from freezing during remote server calls.

### 2. The WSLg Compatibility Engineering
Developing and testing graphical applications inside **Windows Subsystem for Linux (WSLg)** introduced unique challenges:
* **Tray Icon Absence**: WSLg's Weston compositor does not support native notification taskbars. We wrote custom detection code to switch the app's exit behavior from "Minimize to Tray" to "Clean Termination" to avoid leaving orphan background python processes.
* **X11 Positioning Race**: WSLg forces new window maps to center on the active cursor. We bypassed this placement lock by using a `QTimer.singleShot(100, ...)` method to reposition coordinates 100ms after mapping, ensuring windows center perfectly on the screen.
* **Dropdown Selection Grabs**: Under X11 popup constraints, dropdown menus occasionally failed to close after click selections. We connected both the `activated` signal and internal view `clicked` signals to `hidePopup()` to guarantee immediate menu collapse.
* **Modal Window Sticking**: Modal windows occasionally slipped behind the parent window. We set window activation listeners (`QEvent.WindowActivate`) to raise the setup dialog back to the front automatically.

---

## ☁️ AWS Architecture Overview

GoalMate is designed to transition from a local FastAPI mockup server using SQLite to a fully managed, serverless AWS backend.

### Serverless Architecture Diagram

```mermaid
graph TD
    subgraph Client Space (Windows Desktop)
        Client[GoalMate PySide6 App]
        Tray[System Tray Daemon]
    end

    subgraph AWS Serverless Backend
        Gateway[Amazon API Gateway]
        Lambda[AWS Lambda Function]
        DynamoDB[(Amazon DynamoDB Table)]
        Bedrock[Amazon Bedrock / Claude 3 Haiku]
    end

    Client -->|1. JWT Authentication| Cognito[Amazon Cognito User Pool]
    Client -->|2. HTTPS requests| Gateway
    Gateway -->|3. Route trigger| Lambda
    Lambda -->|4. Store Config & History| DynamoDB
    Lambda -->|5. Generate Coaching| Bedrock
```

### AWS Services Used:
* **Amazon API Gateway**: Routes HTTPS client requests to our Lambda function.
* **AWS Lambda (Python 3.12 + Mangum)**: Runs the unified FastAPI backend code in a serverless environment.
* **Amazon DynamoDB**: A Single-Table database hosting user metadata, goal configurations, and check-in history.
* **Amazon Bedrock (Claude 3 Haiku)**: Evaluates user actions and dynamically drafts coaching responses.
* **Amazon Cognito (Phase 2)**: Manages secure user login registrations and token validations.

---

## 🧠 What We Learned
* **Thread Concurrency in GUI**: Designing asynchronous architectures where worker threads communicate back to UI widgets safely via Qt Signals.
* **Cross-Platform Portability**: Overcoming window manager differences between native Windows (DWM), Linux (X11/Wayland), and WSLg.
* **Single-Table DynamoDB Modeling**: Mapping relational items (Goals, Streaks, Histories) into a single partition key (`PK`) and sort key (`SK`) table structure.
* **FastAPI Mangum Integration**: Packaging web frameworks into lightweight AWS Lambda zip targets, preserving local/cloud environment parity.

---

## 🔗 Repository & Setup
* **Repository Link**: [GoalMate GitHub Repository](https://github.com/your-username/GoalMate) *(Private, switching to Public)*

### To run locally (Developer Mode):
1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/GoalMate.git
   cd GoalMate
   ```
2. **Setup virtual environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Start local backend server**:
   ```bash
   python server/app.py
   ```
4. **Start client application**:
   ```bash
   python client/main.py
   ```
