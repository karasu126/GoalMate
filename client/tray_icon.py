from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QStyle
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor
from PySide6.QtCore import Qt

def create_dynamic_icon() -> QIcon:
    """
    Creates a dynamic, modern tray icon using QPainter.
    Draws a glowing neon-indigo circle with a success-green center, 
    representing focus and achievement.
    """
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    
    # Draw outer glow circle (Indigo Accent)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor("#5865F2"))
    painter.drawEllipse(8, 8, 48, 48)
    
    # Draw inner focus circle (Emerald Green)
    painter.setBrush(QColor("#10b981"))
    painter.drawEllipse(22, 22, 20, 20)
    
    painter.end()
    return QIcon(pixmap)


class GoalMateTrayIcon(QSystemTrayIcon):
    """
    Background tray daemon that sits in the OS taskbar.
    Handles double-click events to toggle the main dashboard and manages
    the global application exit sequence.
    """
    def __init__(self, api_client, dashboard_window, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.dashboard_window = dashboard_window
        
        # Assign dynamic icon
        self.setIcon(create_dynamic_icon())
        self.setToolTip("GoalMate - Staying Accountable")
        
        self.setup_menu()
        
        # Connect click triggers (Single or double-click acts as toggle)
        self.activated.connect(self.on_tray_activated)

    def setup_menu(self):
        """
        Creates the right-click context menu.
        """
        menu = QMenu()
        
        # Menu Options
        open_dash_action = menu.addAction("Open Dashboard")
        open_dash_action.triggered.connect(self.show_dashboard)
        menu.setDefaultAction(open_dash_action)

        edit_goal_action = menu.addAction("Edit Goal Settings")
        edit_goal_action.triggered.connect(self.edit_goal_settings)
        
        menu.addSeparator()
        
        exit_action = menu.addAction("Exit Application")
        exit_action.triggered.connect(self.exit_app)
        
        self.setContextMenu(menu)

    def on_tray_activated(self, reason):
        """
        Toggles dashboard visibility when user clicks tray icon.
        """
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            if self.dashboard_window.isVisible():
                self.dashboard_window.hide()
            else:
                self.show_dashboard()

    def show_dashboard(self):
        self.dashboard_window.show()
        self.dashboard_window.raise_()
        self.dashboard_window.activateWindow()
        self.dashboard_window.refresh_data()

    def edit_goal_settings(self):
        self.dashboard_window.on_edit_goal_clicked()

    def exit_app(self):
        """
        Clears tray visibility and triggers normal application shutdown.
        """
        self.hide()  # Remove icon from taskbar
        # Disable system tray reference on dashboard so closeEvent doesn't ignore it
        self.dashboard_window.tray_icon = None
        self.dashboard_window.close()
