from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QTimeEdit, QComboBox, QPushButton, QMessageBox, QCheckBox, QListView
)
from PySide6.QtCore import Qt, QTime
from api_client import ApiClient, ApiWorker
from autostart import enable_autostart, disable_autostart, is_autostart_enabled
from styles import get_stylesheet

class SetupDialog(QDialog):
    """
    Dialog for configuring or editing the user's active goal, 
    daily reminder time, coaching style, and autostart settings.
    """
    def __init__(self, api_client: ApiClient, parent=None, is_edit_mode: bool = False):
        super().__init__(parent)
        self.api_client = api_client
        self.is_edit_mode = is_edit_mode
        self.worker = None

        self.setWindowTitle("GoalMate - Goal Configuration")
        self.setMinimumSize(400, 320)
        self.setStyleSheet(get_stylesheet())
        
        # Center the dialog on screen and make it modal
        self.setWindowModality(Qt.ApplicationModal)
        
        # Track initial states to detect changes for cancel confirmation
        self.initial_goal_name = ""
        self.initial_time = QTime(19, 0)
        self.initial_style = "Friendly"
        self.initial_autostart = is_autostart_enabled()
        
        self.setup_ui()
        if self.is_edit_mode:
            self.load_existing_settings()

    def setup_ui(self):
        """
        Creates the layout and UI components.
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header Section
        self.title_label = QLabel("Set Your Learning Goal", self)
        self.title_label.setObjectName("titleLabel")
        layout.addWidget(self.title_label)

        self.subtitle_label = QLabel(
            "Configure your daily commitment. Consistency starts with a plan.", self
        )
        self.subtitle_label.setObjectName("subTitleLabel")
        self.subtitle_label.setWordWrap(True)
        layout.addWidget(self.subtitle_label)

        # Form Inputs
        # 1. Goal Name
        goal_label = QLabel("What are you learning?", self)
        goal_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(goal_label)
        
        self.goal_input = QLineEdit(self)
        self.goal_input.setPlaceholderText("e.g. AWS Solutions Architect, Python Coding")
        layout.addWidget(self.goal_input)

        # 2. Row layout for Time and Coaching Style
        row_layout = QHBoxLayout()
        row_layout.setSpacing(12)

        # Reminder Time Selector
        time_vbox = QVBoxLayout()
        time_label = QLabel("Daily Reminder Time", self)
        time_label.setStyleSheet("font-weight: bold;")
        time_vbox.addWidget(time_label)
        
        self.time_input = QTimeEdit(self)
        self.time_input.setDisplayFormat("HH:mm")
        self.time_input.setTime(QTime(19, 0))  # Default: 19:00 (7 PM)
        time_vbox.addWidget(self.time_input)
        row_layout.addLayout(time_vbox)

        # Coaching Style Selector
        style_vbox = QVBoxLayout()
        style_label = QLabel("AI Coaching Style", self)
        style_label.setStyleSheet("font-weight: bold;")
        style_vbox.addWidget(style_label)
        
        self.style_input = QComboBox(self)
        self.style_input.setView(QListView())  # Force QListView to make QSS hover delegate rules work
        self.style_input.addItems(["Friendly", "Coach", "Strict", "Military", "Stoic"])
        
        # Connect signals to force close dropdown under WSLg
        self.style_input.activated.connect(lambda: self.style_input.hidePopup())
        self.style_input.view().clicked.connect(lambda index: self.style_input.hidePopup())
        style_vbox.addWidget(self.style_input)
        row_layout.addLayout(style_vbox)

        layout.addLayout(row_layout)

        # 3. Autostart checkbox option
        self.autostart_checkbox = QCheckBox("Launch GoalMate automatically on startup", self)
        self.autostart_checkbox.setChecked(is_autostart_enabled())
        layout.addWidget(self.autostart_checkbox)

        # Separator spacing
        layout.addStretch()

        # Action Buttons Layout
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        # Save/Confirm Button
        self.save_btn = QPushButton("Save Goal", self)
        self.save_btn.setObjectName("primaryButton")
        self.save_btn.clicked.connect(self.on_save_clicked)
        btn_layout.addWidget(self.save_btn)

        # Cancel Button (Only visible if editing an already existing goal)
        if self.is_edit_mode:
            self.cancel_btn = QPushButton("Cancel", self)
            self.cancel_btn.clicked.connect(self.reject)
            btn_layout.addWidget(self.cancel_btn)

        layout.addLayout(btn_layout)

    def load_existing_settings(self):
        """
        Queries the backend for existing goal details and populates fields.
        Uses ApiWorker to perform background request.
        """
        self.save_btn.setEnabled(False)
        self.save_btn.setText("Loading current goal...")
        
        self.worker = ApiWorker(self.api_client.get_goal)
        self.worker.finished.connect(self.on_load_success)
        self.worker.failed.connect(self.on_load_failed)
        self.worker.start()

    def on_load_success(self, goal_data: dict):
        self.save_btn.setEnabled(True)
        self.save_btn.setText("Save Goal")
        
        goal_name = goal_data.get("goal_name", "")
        self.goal_input.setText(goal_name)
        self.initial_goal_name = goal_name
        
        time_str = goal_data.get("reminder_time", "19:00")
        hour, minute = map(int, time_str.split(":"))
        qtime = QTime(hour, minute)
        self.time_input.setTime(qtime)
        self.initial_time = qtime
        
        style = goal_data.get("coaching_style", "Friendly")
        index = self.style_input.findText(style)
        if index >= 0:
            self.style_input.setCurrentIndex(index)
            self.initial_style = style

    def on_load_failed(self, error_msg: str):
        self.save_btn.setEnabled(True)
        self.save_btn.setText("Save Goal")
        # 404 is fine (it means no goal config exists yet)
        if "No active goal set" not in error_msg:
            QMessageBox.warning(self, "Network Error", f"Could not load settings: {error_msg}")

    def on_save_clicked(self):
        """
        Validates inputs and saves to API.
        """
        goal_name = self.goal_input.text().strip()
        reminder_time = self.time_input.time().toString("HH:mm")
        coaching_style = self.style_input.currentText()

        if not goal_name:
            QMessageBox.warning(self, "Validation Error", "Goal name cannot be empty.")
            return

        # Disable buttons during execution to prevent duplicate submission
        self.save_btn.setEnabled(False)
        self.save_btn.setText("Saving configuration...")

        self.worker = ApiWorker(
            self.api_client.save_goal, goal_name, reminder_time, coaching_style
        )
        self.worker.finished.connect(self.on_save_success)
        self.worker.failed.connect(self.on_save_failed)
        self.worker.start()

    def on_save_success(self, response: dict):
        self.save_btn.setEnabled(True)
        self.save_btn.setText("Save Goal")
        
        # Apply autostart preferences locally
        if self.autostart_checkbox.isChecked():
            enable_autostart()
        else:
            disable_autostart()
            
        self.accept()  # Close dialog with success status

    def has_changes(self) -> bool:
        """
        Helper to check if current input values differ from original loaded values.
        """
        current_name = self.goal_input.text().strip()
        current_time = self.time_input.time()
        current_style = self.style_input.currentText()
        current_autostart = self.autostart_checkbox.isChecked()
        
        return (
            current_name != self.initial_goal_name or
            current_time != self.initial_time or
            current_style != self.initial_style or
            current_autostart != self.initial_autostart
        )

    def reject(self):
        """
        Intercepts Cancel/Close triggers and prompts for Save, Don't Save, or Cancel.
        """
        if self.has_changes():
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Unsaved Changes")
            msg_box.setText("You have unsaved changes. Do you want to save them before closing?")
            msg_box.setIcon(QMessageBox.Question)
            
            # Setup custom button options
            save_button = msg_box.addButton("Save", QMessageBox.YesRole)
            discard_button = msg_box.addButton("Don't Save", QMessageBox.NoRole)
            cancel_button = msg_box.addButton("Cancel", QMessageBox.RejectRole)
            
            msg_box.setDefaultButton(save_button)
            msg_box.setStyleSheet(self.styleSheet()) # Ensure dark styling applies to popup prompt
            msg_box.exec()
            
            clicked = msg_box.clickedButton()
            if clicked == save_button:
                # Trigger save logic
                self.on_save_clicked()
            elif clicked == discard_button:
                # Close and discard
                super().reject()
            else:
                # Keep open
                pass
        else:
            super().reject()


    def on_save_failed(self, error_msg: str):
        self.save_btn.setEnabled(True)
        self.save_btn.setText("Save Goal")
        QMessageBox.critical(self, "Error", f"Failed to save settings: {error_msg}")
