# GoalMate 🎯

> **Your AI-Powered Desktop Accountability Partner.** Set goals, log actions, and receive personalized coaching responses tailored to your accountability style.

GoalMate is a native desktop application designed to keep you focused and consistent with your goals. By bridging local desktop convenience with serverless cloud infrastructure, GoalMate pops up at your target reminder time to ask for check-ins, tracking your streaks and utilizing AI coaching models to deliver custom accountability feedback.

---

## 🌟 Vision & What the App Does

Most goal-tracking apps fail because they rely entirely on the user's manual discipline to open the app. GoalMate solves this by being **proactive**:
1. **Background Tray Daemon**: GoalMate runs quietly in your desktop's notification system tray.
2. **Proactive Check-In Popups**: At your scheduled hour, the app intercepts your workspace with a modal, stays-on-top daily check-in screen.
3. **Daily Action Logs**: Choose between completing your task (*"Start Learning"*), taking a rest day (*"Take a Break"* - streak neutral), or dropping it (*"Skip Today"* - breaks your active streak).
4. **AI Accountability Coaching**: GoalMate uses a multi-tiered AI generation pipeline to draft personalized accountability feedback based on your configured coaching style:
   * **Google Gemini (Primary)**: Uses **`gemini-3.1-flash-lite`** when `GEMINI_API_KEY` is configured in the Lambda function. (Bypasses AWS Bedrock Sandbox Service Quotas and Marketplace subscription restrictions).
   * **AWS Bedrock (Secondary Fallback)**: Uses **`amazon.nova-micro-v1:0`** (Amazon Nova Micro) via the unified Converse API if no Gemini key is provided.
   * **Template Presets (Final Fallback)**: Standard mock response text templates used locally or if both cloud API calls fail at runtime.
   * **Coaching Styles**:
     * 🤝 **Friendly**: Supportive, empathetic, and encouraging.
     * 🎓 **Coach**: Guidance-focused, practical advice, and reflection-inducing.
     * ⚠️ **Strict**: Firm, direct, and sets high expectations.
     * 🎖️ **Military**: Direct, intense, disciplinary, and focused on absolute duty.
     * 🧘 **Stoic**: Calm, focused on control, logic, and self-discipline.
5. **Interactive Dashboard**: Track your current streak count, daily checklist status, and view a scrollable 30-day chronological log of your actions and coach messages.

### 📸 Application Interface Gallery

<table border="0">
  <tr>
    <td width="33%" align="center">
      <b>1. Configure Learning Goal</b><br/>
      <img src="docs/gallery/Screenshot%202026-07-13%20212713.png" width="100%" alt="Setup Dialog" />
    </td>
    <td width="33%" align="center">
      <b>2. Active Pending State</b><br/>
      <img src="docs/gallery/Screenshot%202026-07-13%20212733.png" width="100%" alt="Pending Dashboard" />
    </td>
    <td width="33%" align="center">
      <b>3. Active Coaching Streak</b><br/>
      <img src="docs/gallery/Screenshot%202026-07-13%20212830.png" width="100%" alt="Active Dashboard" />
    </td>
  </tr>
</table>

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
    subgraph client["Client Space (Windows Desktop)"]
        Client["GoalMate PySide6 App"]
        Tray["System Tray Daemon"]
    end

    subgraph aws["AWS Serverless Backend"]
        Gateway["Amazon API Gateway"]
        Lambda["AWS Lambda Function"]
        DynamoDB[("Amazon DynamoDB Table")]
        Bedrock["Amazon Bedrock / Nova Micro"]
    end

    subgraph gcp["Google Cloud Space"]
        Gemini["Google Gemini API / gemini-3.1-flash-lite"]
    end

    Client -->|"1. HTTPS Requests"| Gateway
    Gateway -->|"2. Route Trigger"| Lambda
    Lambda -->|"3. Store Config & History"| DynamoDB
    Lambda -->|"4a. Generate Coaching (Primary)"| Gemini
    Lambda -->|"4b. Generate Coaching (Secondary)"| Bedrock
```

### Serverless Services Used:
* **Amazon API Gateway**: Routes HTTPS client requests to our Lambda function.
* **AWS Lambda (Python 3.12 + Mangum)**: Runs the unified FastAPI backend code in a serverless environment.
* **Amazon DynamoDB**: A Single-Table database hosting goal configurations and check-in history.
* **Google Gemini API**: Serves as the primary AI engine (targeting the `gemini-3.1-flash-lite` model) to bypass AWS daily token quota limits on sandbox accounts.
* **Amazon Bedrock**: Serves as the secondary AI coaching engine (invoking `amazon.nova-micro-v1:0` via the Converse API).

## ⚙️ AI Routing Pipeline & AWS Sandbox Quota Design

During development, we encountered AWS account restrictions that led us to design a robust multi-tiered AI routing pipeline:

1. **Why Gemini as Primary (`gemini-3.1-flash-lite`)**:
   * **AWS Bedrock Quotas**: Sandbox/new AWS accounts default to a service quota limit of **0 tokens per day** for most text generation models. Invoking them immediately returns a `ThrottlingException: Too many tokens per day`.
   * **AWS Marketplace Restrictions**: Accessing third-party models (like Claude or Llama) requires AWS Marketplace subscriptions, which are blocked on standard developer IAM roles without admin permissions, throwing `AccessDeniedException`.
   * **The Solution**: We integrated Google Gemini API via lightweight standard library `urllib` calls. It is free, has no marketplace signup requirements, and provides instant, unrestricted text generation.
2. **Bedrock as Secondary Fallback (`amazon.nova-micro-v1:0`)**:
   * We upgraded Bedrock integration to the modern **Bedrock Converse API** (`converse`) and configured it to target Amazon's native **Nova Micro** model.
   * If a developer requests quota increases from AWS, they can simply remove the `GEMINI_API_KEY` environment variable, and the backend automatically routes requests to Amazon Bedrock.
3. **Template Presets as Final Fallback**:
   * If both APIs fail (due to API key errors, quota limits, or network timeouts), the Lambda function gracefully falls back to structured mock templates, maintaining high availability for the desktop client.

---

## 🧠 What We Learned
* **Thread Concurrency in GUI**: Designing asynchronous architectures where worker threads communicate back to UI widgets safely via Qt Signals.
* **Cross-Platform Portability**: Overcoming window manager differences between native Windows (DWM), Linux (X11/Wayland), and WSLg.
* **Single-Table DynamoDB Modeling**: Mapping relational items (Goals, Streaks, Histories) into a single partition key (`PK`) and sort key (`SK`) table structure.
* **FastAPI Mangum Integration**: Packaging web frameworks into lightweight AWS Lambda zip targets, preserving local/cloud environment parity.

---

## 🔗 Repository & Setup
* **Repository Link**: [GoalMate GitHub Repository](https://github.com/karasu126/GoalMate)

### To run locally (Developer Mode):
1. **Clone the repository**:
   ```bash
   git clone https://github.com/karasu126/GoalMate.git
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
