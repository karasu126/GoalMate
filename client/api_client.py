import requests
from typing import Dict, List, Optional, Any, Callable
from PySide6.QtCore import QThread, Signal

class ApiClient:
    """
    Handles HTTP requests to the backend (FastAPI Mock Server or AWS API Gateway).
    All methods perform synchronous HTTP requests, which should be run inside 
    background threads (using ApiWorker) to avoid freezing the PySide6 UI.
    """
    def __init__(self, base_url: str = "https://aachtjqcvd.execute-api.us-east-1.amazonaws.com/"):
        self.base_url = base_url.rstrip('/')

    def get_goal(self) -> Dict[str, Any]:
        """
        Retrieves the active goal.
        Raises an exception if the goal is not configured (404) or on network failure.
        """
        response = requests.get(f"{self.base_url}/api/goal", timeout=15)
        if response.status_code == 404:
            raise ValueError("No active goal set.")
        response.raise_for_status()
        return response.json()

    def save_goal(self, goal_name: str, reminder_time: str, coaching_style: str) -> Dict[str, Any]:
        """
        Saves or updates the active goal.
        """
        payload = {
            "goal_name": goal_name,
            "reminder_time": reminder_time,
            "coaching_style": coaching_style
        }
        response = requests.post(f"{self.base_url}/api/goal", json=payload, timeout=15)
        response.raise_for_status()
        return response.json()

    def submit_action(self, action: str) -> Dict[str, Any]:
        """
        Logs the daily user action and retrieves the AI coaching response.
        action: 'Start Learning', 'Take a Break', or 'Skip Today'
        """
        payload = {"action": action}
        response = requests.post(f"{self.base_url}/api/action", json=payload, timeout=15)
        response.raise_for_status()
        return response.json()

    def get_dashboard(self) -> Dict[str, Any]:
        """
        Fetches the aggregated dashboard data (goal details, streak, history, and today's status).
        """
        response = requests.get(f"{self.base_url}/api/dashboard", timeout=15)
        response.raise_for_status()
        return response.json()

    def get_history(self) -> List[Dict[str, Any]]:
        """
        Fetches the complete history of user actions.
        """
        response = requests.get(f"{self.base_url}/api/history", timeout=15)
        response.raise_for_status()
        return response.json()


class ApiWorker(QThread):
    """
    Generic QThread to run API requests in the background, keeping the PySide6 UI smooth.
    Emits custom signals when the request succeeds or fails.
    
    Usage:
        client = ApiClient()
        self.worker = ApiWorker(client.get_dashboard)
        self.worker.finished.connect(self.on_success)
        self.worker.failed.connect(self.on_error)
        self.worker.start()
    """
    # Define custom Qt Signals
    finished = Signal(dict)  # Emitted when request succeeds (returns JSON payload)
    failed = Signal(str)     # Emitted when an exception occurs (returns error message string)

    def __init__(self, api_func: Callable[..., Any], *args: Any, **kwargs: Any):
        super().__init__()
        self.api_func = api_func
        self.args = args
        self.kwargs = kwargs

    def run(self) -> None:
        try:
            # Execute the API function in the background thread
            result = self.api_func(*self.args, **self.kwargs)
            # Send result back to the main thread safely
            if isinstance(result, list):
                # Wrap list in a dictionary since PySide6 signals are typed
                self.finished.emit({"data": result})
            else:
                self.finished.emit(result)
        except Exception as e:
            # Catch network/validation exceptions and pass the string message to UI
            self.failed.emit(str(e))
