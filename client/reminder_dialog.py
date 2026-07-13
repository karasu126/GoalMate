from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMessageBox, QFrame, QWidget
)
from PySide6.QtCore import Qt
from api_client import ApiClient, ApiWorker
from styles import get_stylesheet

class ReminderDialog(QDialog):
    """
    Accountability reminder popup that interrupts the user at the scheduled time.
    Requires explicit action (Start Learning, Take a Break, or Skip Today) and
    displays the generated AI coaching response.
    """
    def __init__(self, api_client: ApiClient, goal_name: str, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.goal_name = goal_name
        self.worker = None

        self.setWindowTitle("GoalMate - Daily Check-in")
        self.setMinimumSize(450, 250)
        self.setStyleSheet(get_stylesheet())
        
        # Window flags: Frameless and Stays on Top to prevent dragging or skipping.
        self.setWindowFlags(
            Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        
        # Prevent clicks on the background app until this dialog is dealt with
        self.setWindowModality(Qt.ApplicationModal)
        
        self.setup_ui()

    def setup_ui(self):
        """
        Builds the visual interface.
        """
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Wrapper Card Frame for polished aesthetic
        card = QFrame(self)
        card.setObjectName("cardFrame")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(16)
        
        # 1. Title
        title_label = QLabel("Daily Accountability Check", self)
        title_label.setObjectName("titleLabel")
        title_label.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title_label)
        
        # 2. Main Question Prompts
        self.prompt_label = QLabel(
            "It's time to show up for your goal:", self
        )
        self.prompt_label.setObjectName("subTitleLabel")
        self.prompt_label.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(self.prompt_label)
        
        self.goal_label = QLabel(self.goal_name, self)
        self.goal_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff;")
        self.goal_label.setAlignment(Qt.AlignCenter)
        self.goal_label.setWordWrap(True)
        card_layout.addWidget(self.goal_label)
        
        # 3. AI response placeholder (hidden initially)
        self.ai_response_label = QLabel(self)
        self.ai_response_label.setStyleSheet("font-size: 14px; font-style: italic; color: #ff9f43; padding: 10px;")
        self.ai_response_label.setAlignment(Qt.AlignCenter)
        self.ai_response_label.setWordWrap(True)
        self.ai_response_label.hide()
        card_layout.addWidget(self.ai_response_label)
        
        # 4. Buttons Row (Start, Break, Skip)
        self.btn_widget = QWidget(self)
        self.btn_layout = QHBoxLayout(self.btn_widget)
        self.btn_layout.setContentsMargins(0, 0, 0, 0)
        self.btn_layout.setSpacing(12)
        
        self.learn_btn = QPushButton("Start Learning", self)
        self.learn_btn.setObjectName("learnButton")
        self.learn_btn.clicked.connect(lambda: self.on_action_clicked("Start Learning"))
        self.btn_layout.addWidget(self.learn_btn)
        
        self.break_btn = QPushButton("Take a Break", self)
        self.break_btn.setObjectName("breakButton")
        self.break_btn.clicked.connect(lambda: self.on_action_clicked("Take a Break"))
        self.btn_layout.addWidget(self.break_btn)
        
        self.skip_btn = QPushButton("Skip Today", self)
        self.skip_btn.setObjectName("skipButton")
        self.skip_btn.clicked.connect(lambda: self.on_action_clicked("Skip Today"))
        self.btn_layout.addWidget(self.skip_btn)
        
        card_layout.addWidget(self.btn_widget)
        
        # 5. Dismiss Button (hidden initially)
        self.dismiss_btn = QPushButton("Got it, Let's go!", self)
        self.dismiss_btn.setObjectName("primaryButton")
        self.dismiss_btn.clicked.connect(self.accept)
        self.dismiss_btn.hide()
        card_layout.addWidget(self.dismiss_btn)
        
        main_layout.addWidget(card)

    def on_action_clicked(self, action: str):
        """
        Executes action request.
        """
        # Disable all buttons and show loading feedback
        self.learn_btn.setEnabled(False)
        self.break_btn.setEnabled(False)
        self.skip_btn.setEnabled(False)
        
        self.prompt_label.setText("Asking your AI Accountability Coach...")
        self.goal_label.setText(f"Action: {action}")
        
        self.worker = ApiWorker(self.api_client.submit_action, action)
        self.worker.finished.connect(self.on_action_success)
        self.worker.failed.connect(self.on_action_failed)
        self.worker.start()

    def on_action_success(self, response: dict):
        # Retrieve generated accountability text
        ai_msg = response.get("ai_response", "Consistency is key.")
        
        # Update layout elements to display response
        self.prompt_label.setText("Message from your AI Coach:")
        self.goal_label.hide()
        self.btn_widget.hide()
        
        self.ai_response_label.setText(f'"{ai_msg}"')
        self.ai_response_label.show()
        
        self.dismiss_btn.show()
        self.adjustSize()

    def on_action_failed(self, error_msg: str):
        # Restore button state for retry
        self.learn_btn.setEnabled(True)
        self.break_btn.setEnabled(True)
        self.skip_btn.setEnabled(True)
        
        self.prompt_label.setText("It's time to show up for your goal:")
        self.goal_label.setText(self.goal_name)
        
        QMessageBox.critical(self, "Network Failure", f"Failed to log action: {error_msg}")

    def closeEvent(self, event):
        """
        Prevents closing the window (Alt+F4/X button) until the user logs an action.
        """
        if not hasattr(self, 'dismiss_btn') or not self.dismiss_btn.isVisible():
            event.ignore()
        else:
            event.accept()

    def keyPressEvent(self, event):
        """
        Disables the Escape key to enforce accountability checks.
        """
        if event.key() == Qt.Key_Escape:
            event.ignore()
        else:
            super().keyPressEvent(event)

    def showEvent(self, event):
        """
        Centers the reminder dialog popup on screen dynamically.
        """
        super().showEvent(event)
        screen = self.screen().availableGeometry()
        size = self.geometry()
        x = screen.x() + (screen.width() - size.width()) // 2
        y = screen.y() + (screen.height() - size.height()) // 2
        self.move(x, y)

