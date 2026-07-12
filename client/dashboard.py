import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QScrollArea, QFrame, QMessageBox, QApplication, QDialog
)
from PySide6.QtCore import Qt
from api_client import ApiClient, ApiWorker
from setup_dialog import SetupDialog
from styles import get_stylesheet

def is_wsl() -> bool:
    """
    Detects if the application is running inside Windows Subsystem for Linux (WSL).
    """
    if "WSL_DISTRO_NAME" in os.environ:
        return True
    try:
        with open("/proc/version", "r") as f:
            if "microsoft" in f.read().lower():
                return True
    except:
        pass
    return False


class DashboardWindow(QMainWindow):
    """
    Main user interface window for GoalMate.
    Displays active goals, streaks, today's status, and a history log of recent decisions.
    """
    def __init__(self, api_client: ApiClient):
        super().__init__()
        self.api_client = api_client
        self.tray_icon = None  # Will be set by main orchestrator
        self.worker = None
        self.active_dialog = None

        self.setWindowTitle("GoalMate - Dashboard")
        self.setMinimumSize(600, 500)
        self.setStyleSheet(get_stylesheet())
        
        self.setup_ui()
        self.refresh_data()

    def setup_ui(self):
        """
        Creates the layouts, labels, cards, and scrolling list widgets.
        """
        # Main central widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(16)

        # ==========================================
        # 1. HEADER CARD (Goal Configuration Info)
        # ==========================================
        self.header_card = QFrame(self)
        self.header_card.setObjectName("cardFrame")
        header_layout = QHBoxLayout(self.header_card)
        header_layout.setContentsMargins(20, 16, 20, 16)
        
        info_layout = QVBoxLayout()
        self.app_title = QLabel("GoalMate Dashboard", self)
        self.app_title.setObjectName("titleLabel")
        info_layout.addWidget(self.app_title)

        # Dynamic goal name display
        self.goal_desc_label = QLabel("No active goal set. Click edit to configure.", self)
        self.goal_desc_label.setObjectName("subTitleLabel")
        self.goal_desc_label.setWordWrap(True)
        info_layout.addWidget(self.goal_desc_label)
        
        header_layout.addLayout(info_layout, stretch=3)

        # Edit settings button
        self.edit_btn = QPushButton("Edit Goal", self)
        self.edit_btn.setObjectName("primaryButton")
        self.edit_btn.clicked.connect(self.on_edit_goal_clicked)
        header_layout.addWidget(self.edit_btn, stretch=1, alignment=Qt.AlignVCenter)

        main_layout.addWidget(self.header_card)

        # ==========================================
        # 2. STATS PANELS (Streak & Today's Status)
        # ==========================================
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(12)

        # --- A. Streak Card ---
        self.streak_card = QFrame(self)
        self.streak_card.setObjectName("cardFrame")
        streak_layout = QVBoxLayout(self.streak_card)
        streak_layout.setContentsMargins(16, 16, 16, 16)
        streak_layout.setSpacing(4)
        
        streak_title = QLabel("CURRENT STREAK", self)
        streak_title.setStyleSheet("font-size: 11px; font-weight: bold; color: #8a8d93;")
        streak_layout.addWidget(streak_title)
        
        streak_count_layout = QHBoxLayout()
        self.streak_num_label = QLabel("0", self)
        self.streak_num_label.setObjectName("streakCount")
        streak_count_layout.addWidget(self.streak_num_label)
        
        self.streak_unit_label = QLabel("days", self)
        self.streak_unit_label.setObjectName("streakUnit")
        self.streak_unit_label.setAlignment(Qt.AlignBottom | Qt.AlignLeft)
        self.streak_unit_label.setStyleSheet("padding-bottom: 8px;")
        streak_count_layout.addWidget(self.streak_unit_label)
        streak_count_layout.addStretch()
        
        streak_layout.addLayout(streak_count_layout)
        stats_layout.addWidget(self.streak_card)

        # --- B. Today's Action Status Card ---
        self.status_card = QFrame(self)
        self.status_card.setObjectName("cardFrame")
        status_layout = QVBoxLayout(self.status_card)
        status_layout.setContentsMargins(16, 16, 16, 16)
        status_layout.setSpacing(8)
        
        status_title = QLabel("TODAY'S STATUS", self)
        status_title.setStyleSheet("font-size: 11px; font-weight: bold; color: #8a8d93;")
        status_layout.addWidget(status_title)
        
        self.status_value_label = QLabel("Pending Check-in", self)
        self.status_value_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #ff9f43;")
        status_layout.addWidget(self.status_value_label)
        
        self.status_sub_label = QLabel("Reminder is active in background.", self)
        self.status_sub_label.setObjectName("subTitleLabel")
        status_layout.addWidget(self.status_sub_label)
        
        stats_layout.addWidget(self.status_card)
        main_layout.addLayout(stats_layout)

        # ==========================================
        # 3. HISTORY LOG SECTION
        # ==========================================
        history_title = QLabel("Activity History (Last 30 Days)", self)
        history_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
        main_layout.addWidget(history_title)

        # Scrolling Container
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        
        # Inner widget that holds historical row entries
        self.history_content = QWidget()
        self.history_content.setStyleSheet("background-color: transparent;")
        self.history_list_layout = QVBoxLayout(self.history_content)
        self.history_list_layout.setContentsMargins(0, 0, 0, 0)
        self.history_list_layout.setSpacing(8)
        self.history_list_layout.addStretch()  # Initial spacers
        
        self.scroll_area.setWidget(self.history_content)
        main_layout.addWidget(self.scroll_area)

        # ==========================================
        # 4. FOOTER CONTROLS
        # ==========================================
        footer_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("Refresh Data", self)
        self.refresh_btn.clicked.connect(self.refresh_data)
        footer_layout.addWidget(self.refresh_btn)
        
        footer_layout.addStretch()
        
        # dynamic exit button behavior for WSL context
        self.hide_btn = QPushButton(self)
        self.hide_btn.setObjectName("primaryButton")
        if is_wsl():
            self.hide_btn.setText("Exit Application")
            self.hide_btn.clicked.connect(QApplication.quit)
        else:
            self.hide_btn.setText("Close to Tray")
            self.hide_btn.clicked.connect(self.hide)
            
        footer_layout.addWidget(self.hide_btn)

        main_layout.addLayout(footer_layout)

    def refresh_data(self):
        """
        Pulls refreshed stats and logs from the backend.
        Runs asynchronously via ApiWorker.
        """
        self.refresh_btn.setEnabled(False)
        self.refresh_btn.setText("Syncing...")
        
        self.worker = ApiWorker(self.api_client.get_dashboard)
        self.worker.finished.connect(self.on_refresh_success)
        self.worker.failed.connect(self.on_refresh_failed)
        self.worker.start()

    def on_refresh_success(self, data: dict):
        self.refresh_btn.setEnabled(True)
        self.refresh_btn.setText("Refresh Data")
        
        # 1. Update active goal display
        active_goal = data.get("active_goal")
        if active_goal:
            name = active_goal.get("goal_name", "")
            time = active_goal.get("reminder_time", "")
            style = active_goal.get("coaching_style", "")
            self.goal_desc_label.setText(f"Goal: {name}\nReminder set for: {time} | Coaching Style: {style}")
        else:
            self.goal_desc_label.setText("No active goal configured. Click 'Edit Goal' to start.")

        # 2. Update streak label
        streak = data.get("current_streak", 0)
        self.streak_num_label.setText(str(streak))

        # 3. Update today status
        status_val = data.get("today_status", "Pending")
        self.status_value_label.setText(status_val)
        
        # Format colors dynamically based on action taken
        if status_val == "Start Learning":
            self.status_value_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #10b981;")
            self.status_sub_label.setText("Great job! Keep staying consistent today.")
        elif status_val == "Take a Break":
            self.status_value_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #f59e0b;")
            self.status_sub_label.setText("Rest day logged. Rest is part of progress.")
        elif status_val == "Skip Today":
            self.status_value_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #ef4444;")
            self.status_sub_label.setText("Session skipped. Make sure to commit tomorrow!")
        else:
            self.status_value_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #ff9f43;")
            self.status_sub_label.setText("Reminder is active in background.")

        # 4. Render History list
        self.render_history_list(data.get("history", []))

    def on_refresh_failed(self, error_msg: str):
        self.refresh_btn.setEnabled(True)
        self.refresh_btn.setText("Refresh Data")
        QMessageBox.warning(self, "Sync Warning", f"Could not sync with backend database: {error_msg}")

    def render_history_list(self, history: list):
        """
        Clears existing history card widgets and populates new rows.
        """
        # Clear current layout elements (except the final spacer stretch)
        while self.history_list_layout.count() > 1:
            item = self.history_list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not history:
            no_data_label = QLabel("No check-ins recorded yet.", self)
            no_data_label.setStyleSheet("color: #8a8d93; font-style: italic; padding: 20px;")
            no_data_label.setAlignment(Qt.AlignCenter)
            self.history_list_layout.insertWidget(0, no_data_label)
            return

        # Render list backward (from index 0)
        for index, item in enumerate(history):
            card = QFrame(self.scroll_area)
            card.setObjectName("historyCard")
            
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)
            card_layout.setSpacing(6)

            # Header row (Date & Action badge)
            header = QHBoxLayout()
            
            date_label = QLabel(item.get("date", ""), card)
            date_label.setStyleSheet("font-weight: bold; color: #ffffff;")
            header.addWidget(date_label)
            
            action = item.get("action", "")
            action_badge = QLabel(action, card)
            if action == "Start Learning":
                action_badge.setStyleSheet("font-weight: bold; color: #10b981; padding: 2px 6px; border: 1px solid #10b981; border-radius: 4px;")
            elif action == "Take a Break":
                action_badge.setStyleSheet("font-weight: bold; color: #f59e0b; padding: 2px 6px; border: 1px solid #f59e0b; border-radius: 4px;")
            else:
                action_badge.setStyleSheet("font-weight: bold; color: #ef4444; padding: 2px 6px; border: 1px solid #ef4444; border-radius: 4px;")
                
            header.addWidget(action_badge)
            header.addStretch()
            
            card_layout.addLayout(header)

            # Response statement row
            ai_lbl = QLabel(f'"{item.get("ai_response", "")}"', card)
            ai_lbl.setStyleSheet("color: #8a8d93; font-style: italic;")
            ai_lbl.setWordWrap(True)
            card_layout.addWidget(ai_lbl)
            
            self.history_list_layout.insertWidget(index, card)

    def on_edit_goal_clicked(self):
        """
        Opens setup wizard in edit mode. Refreshes data on dialog confirm.
        Centers the dialog relative to this dashboard window before executing.
        """
        self.active_dialog = SetupDialog(self.api_client, parent=self, is_edit_mode=True)
        
        # Center relative to parent (dashboard) geometry
        parent_geom = self.geometry()
        x = parent_geom.x() + (parent_geom.width() - 400) // 2
        y = parent_geom.y() + (parent_geom.height() - 320) // 2
        self.active_dialog.move(x, y)
        
        # Force placement correction via QTimer to bypass X11/WSLg initial positioning override
        from PySide6.QtCore import QTimer
        QTimer.singleShot(100, lambda: self.active_dialog.move(x, y) if self.active_dialog else None)
        
        if self.active_dialog.exec() == QDialog.Accepted:
            self.refresh_data()
        self.active_dialog = None

    def closeEvent(self, event):
        """
        Overrides close event. Exits if running in WSL to prevent phantom daemon processes,
        otherwise hides to tray.
        """
        if is_wsl():
            event.accept()
            QApplication.quit()
        elif self.tray_icon and self.tray_icon.isVisible():
            event.ignore()
            self.hide()
        else:
            event.accept()

    def changeEvent(self, event):
        """
        Ensures that if the dashboard is minimized or restored, 
        the active modal dialog follows the same state.
        """
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.WindowStateChange:
            if self.active_dialog:
                if self.isMinimized():
                    self.active_dialog.showMinimized()
                else:
                    self.active_dialog.showNormal()
                    self.active_dialog.raise_()
                    self.active_dialog.activateWindow()
        super().changeEvent(event)

    def event(self, event):
        """
        Intercepts window activation and forces any active modal setup dialog
        to stay on top of the dashboard, fixing WSLg multi-window layering bugs.
        """
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.WindowActivate and self.active_dialog:
            self.active_dialog.raise_()
            self.active_dialog.activateWindow()
        return super().event(event)

    def showEvent(self, event):
        """
        Centers the dashboard window on the active screen during initial launch.
        Uses a QTimer single-shot workaround to override WSLg/X11 window placement logic.
        """
        super().showEvent(event)
        if not hasattr(self, '_centered'):
            self._centered = True
            screen = self.screen().availableGeometry()
            size = self.geometry()
            x = screen.x() + (screen.width() - size.width()) // 2
            y = screen.y() + (screen.height() - size.height()) // 2
            self.move(x, y)
            
            from PySide6.QtCore import QTimer
            QTimer.singleShot(100, lambda: self.move(x, y))

