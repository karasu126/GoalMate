import sys
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
from PySide6.QtCore import QObject, QTimer, QTime, QDate, Qt

from api_client import ApiClient, ApiWorker
from setup_dialog import SetupDialog
from reminder_dialog import ReminderDialog
from dashboard import DashboardWindow
from tray_icon import GoalMateTrayIcon

class GoalMateOrchestrator(QObject):
    """
    App orchestrator that coordinates system state.
    Runs a background polling loop to check if the reminder popup should trigger.
    """
    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        self.api_client = ApiClient()
        self.dashboard = None
        self.tray_icon = None
        
        # Track last date a reminder popped up to avoid opening it multiple times a day
        self.last_popup_date = ""
        self.reminder_dialog_open = False

        # Start checking loop
        self.init_startup()

    def init_startup(self):
        """
        Validates connection and runs setup wizard if no goal is configured.
        """
        # Synchronous initial check to see if goal exists (since the UI hasn't started yet)
        try:
            self.api_client.get_goal()
            # Goal exists, proceed to load main app
            self.launch_main_app()
        except ValueError:
            # 404: No active goal set. Run Setup Dialog.
            self.run_initial_setup()
        except Exception as e:
            # Network issue (backend server is not running)
            QMessageBox.critical(
                None, 
                "Connection Error", 
                f"Cannot connect to the GoalMate server.\n"
                f"Please ensure mock_server.py is running on localhost:8000.\n\nError: {e}"
            )
            self.app.quit()

    def run_initial_setup(self):
        """
        Runs the Setup Wizard for first-time configurations.
        Centers the dialog on screen before displaying.
        """
        dialog = SetupDialog(self.api_client, is_edit_mode=False)
        
        # Center dialog relative to screen available geometry
        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.x() + (screen.width() - 400) // 2
        y = screen.y() + (screen.height() - 320) // 2
        dialog.move(x, y)
        
        # Single-shot timer to override WSLg window placement override
        QTimer.singleShot(100, lambda: dialog.move(x, y))
        
        if dialog.exec() == QDialog.Accepted:
            self.launch_main_app()
        else:
            # User canceled initial configuration, shut down
            self.app.quit()

    def launch_main_app(self):
        """
        Instantiates UI windows, tray widgets, and activates timers.
        """
        # 1. Create the dashboard window
        self.dashboard = DashboardWindow(self.api_client)
        
        # 2. Create the system tray daemon
        self.tray_icon = GoalMateTrayIcon(self.api_client, self.dashboard)
        self.tray_icon.show()
        
        # Cross-reference tray icon reference to prevent close event exit
        self.dashboard.tray_icon = self.tray_icon
        
        # Show Dashboard initially so the user knows the app launched successfully
        self.dashboard.show()

        # 3. Setup Scheduler Timer (triggers check every 15 seconds)
        self.check_timer = QTimer(self)
        self.check_timer.timeout.connect(self.trigger_background_sync)
        self.check_timer.start(15000)  # 15 seconds (responsive check-in intervals)

    def trigger_background_sync(self):
        """
        Initiates a background sync to fetch today's status.
        """
        # Do not sync or open if a reminder dialog is already active on screen
        if self.reminder_dialog_open:
            return
            
        self.sync_worker = ApiWorker(self.api_client.get_dashboard)
        self.sync_worker.finished.connect(self.evaluate_reminder_state)
        self.sync_worker.start()

    def evaluate_reminder_state(self, dashboard_data: dict):
        """
        Verifies if current time matches scheduled time and trigger reminder.
        """
        active_goal = dashboard_data.get("active_goal")
        if not active_goal:
            return
            
        today_status = dashboard_data.get("today_status", "Pending")
        
        # If user has already made a decision (Learn, Break, Skip), do not show popup
        if today_status != "Pending":
            return
            
        # Get target configurations
        goal_name = active_goal.get("goal_name", "")
        scheduled_time_str = active_goal.get("reminder_time", "19:00")
        
        # Check current dates
        current_time = QTime.currentTime()
        current_date_str = QDate.currentDate().toString(Qt.ISODate)
        
        # Parse target reminder time
        hour, minute = map(int, scheduled_time_str.split(":"))
        target_time = QTime(hour, minute)
        
        # Trigger popup if current time is equal to or past target time,
        # AND it hasn't popped up yet today
        if current_time >= target_time and self.last_popup_date != current_date_str:
            self.last_popup_date = current_date_str
            self.show_reminder_popup(goal_name)

    def show_reminder_popup(self, goal_name: str):
        """
        Spawns the modal stays-on-top reminder popup.
        """
        self.reminder_dialog_open = True
        
        # Force minimize dashboard or hide if open to avoid visual clutter
        if self.dashboard.isVisible():
            self.dashboard.hide()
            
        popup = ReminderDialog(self.api_client, goal_name)
        
        # Center popup on screen (450x250 size)
        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.x() + (screen.width() - 450) // 2
        y = screen.y() + (screen.height() - 250) // 2
        popup.move(x, y)
        
        # Single-shot timer to override WSLg window placement override
        QTimer.singleShot(100, lambda: popup.move(x, y))
        
        popup.exec()  # Modal loop halts execution until dismissed
        
        self.reminder_dialog_open = False
        
        # Refresh dashboard data after check-in and reveal dashboard
        self.dashboard.refresh_data()
        self.dashboard.show()
        self.dashboard.raise_()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Import WSL helper from dashboard
    from dashboard import is_wsl
    
    # Critical: Prevent the app from exiting when the dashboard window is closed/hidden,
    # EXCEPT when running in WSL (since WSL doesn't support taskbar system tray UI)
    app.setQuitOnLastWindowClosed(not is_wsl())
    
    # Initialize the global orchestrator
    orchestrator = GoalMateOrchestrator(app)
    
    sys.exit(app.exec())
