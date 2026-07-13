import unittest
import os
import sqlite3
import datetime
from server.database import SQLiteDatabase, _compute_streak_from_history
from server.ai_generator import TemplateGenerator

class TestGoalMateBackend(unittest.TestCase):
    def setUp(self):
        # Setup a temporary in-memory or file SQLite database for isolated test execution
        self.db_file = "test_goalmate.db"
        self.db = SQLiteDatabase(self.db_file)

    def tearDown(self):
        # Cleanup test database file after run completes
        if os.path.exists(self.db_file):
            os.remove(self.db_file)

    def test_goal_save_and_retrieve(self):
        """
        Verify that goals are saved and fetched correctly with active state filters.
        """
        self.db.save_goal("Study C++ Arduino", "07:30", "Stoic")
        goal = self.db.get_goal()
        
        self.assertIsNotNone(goal)
        self.assertEqual(goal["goal_name"], "Study C++ Arduino")
        self.assertEqual(goal["reminder_time"], "07:30")
        self.assertEqual(goal["coaching_style"], "Stoic")

    def test_history_logging(self):
        """
        Verify daily check-in actions write correctly to log history.
        """
        today_str = datetime.date.today().isoformat()
        self.db.add_history_log(today_str, "Study C++ Arduino", "Start Learning", "Keep focus, stay strong.")
        
        history = self.db.get_history()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["date"], today_str)
        self.assertEqual(history[0]["action"], "Start Learning")
        self.assertEqual(history[0]["ai_response"], "Keep focus, stay strong.")

    def test_streak_calculations(self):
        """
        Verify streak increments on consecutive logins, skips on breaks, and resets on Skips.
        """
        today = datetime.date.today()
        
        # Scenario 1: Empty history -> streak 0
        history = []
        self.assertEqual(_compute_streak_from_history(history), 0)

        # Scenario 2: Action logged today is "Start Learning" -> streak 1
        history = [
            {"date": today.isoformat(), "action": "Start Learning"}
        ]
        self.assertEqual(_compute_streak_from_history(history), 1)

        # Scenario 3: Start Learning today + Start Learning yesterday -> streak 2
        history = [
            {"date": today.isoformat(), "action": "Start Learning"},
            {"date": (today - datetime.timedelta(days=1)).isoformat(), "action": "Start Learning"}
        ]
        self.assertEqual(_compute_streak_from_history(history), 2)

        # Scenario 4: Start Learning today + Take a Break yesterday + Start Learning 2 days ago -> streak 2 (break is neutral)
        history = [
            {"date": today.isoformat(), "action": "Start Learning"},
            {"date": (today - datetime.timedelta(days=1)).isoformat(), "action": "Take a Break"},
            {"date": (today - datetime.timedelta(days=2)).isoformat(), "action": "Start Learning"}
        ]
        self.assertEqual(_compute_streak_from_history(history), 2)

        # Scenario 5: Start Learning today + Skip Today yesterday + Start Learning 2 days ago -> streak 1 (skip resets streak)
        history = [
            {"date": today.isoformat(), "action": "Start Learning"},
            {"date": (today - datetime.timedelta(days=1)).isoformat(), "action": "Skip Today"},
            {"date": (today - datetime.timedelta(days=2)).isoformat(), "action": "Start Learning"}
        ]
        self.assertEqual(_compute_streak_from_history(history), 1)

    def test_template_responses(self):
        """
        Verify template responses yield valid, styled response strings.
        """
        generator = TemplateGenerator()
        msg = generator.generate_coaching_message("Military", "Start Learning", "Run 5K")
        self.assertIsInstance(msg, str)
        self.assertTrue(len(msg) > 0)

if __name__ == "__main__":
    unittest.main()
