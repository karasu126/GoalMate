import sqlite3
import datetime
from typing import Dict, List, Optional
import boto3
from boto3.dynamodb.conditions import Key
try:
    import config
except ImportError:
    from server import config


class DatabaseInterface:
    """
    Interface definition for GoalMate database adapters.
    """
    def get_goal(self) -> Optional[dict]:
        raise NotImplementedError()

    def save_goal(self, goal_name: str, reminder_time: str, coaching_style: str) -> dict:
        raise NotImplementedError()

    def get_history(self) -> List[dict]:
        raise NotImplementedError()

    def add_history_log(self, date_str: str, goal_name: str, action: str, ai_response: str) -> dict:
        raise NotImplementedError()

    def calculate_streak(self) -> int:
        raise NotImplementedError()


class SQLiteDatabase(DatabaseInterface):
    """
    SQLite implementation of database layer for LOCAL mode.
    """
    def __init__(self, db_file: str = "goalmate.db"):
        self.db_file = db_file
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    goal_name TEXT NOT NULL,
                    reminder_time TEXT NOT NULL,
                    coaching_style TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    goal_name TEXT NOT NULL,
                    action TEXT NOT NULL,
                    ai_response TEXT NOT NULL
                )
            """)
            conn.commit()

    def get_goal(self) -> Optional[dict]:
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT goal_name, reminder_time, coaching_style FROM goals WHERE is_active = 1 LIMIT 1"
            )
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "goal_name": row[0],
                "reminder_time": row[1],
                "coaching_style": row[2]
            }

    def save_goal(self, goal_name: str, reminder_time: str, coaching_style: str) -> dict:
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE goals SET is_active = 0")
            cursor.execute(
                "INSERT INTO goals (goal_name, reminder_time, coaching_style, is_active) VALUES (?, ?, ?, 1)",
                (goal_name, reminder_time, coaching_style)
            )
            conn.commit()
        return {
            "goal_name": goal_name,
            "reminder_time": reminder_time,
            "coaching_style": coaching_style
        }

    def get_history(self) -> List[dict]:
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT date, goal_name, action, ai_response FROM history ORDER BY date DESC"
            )
            rows = cursor.fetchall()
            return [
                {
                    "date": r[0],
                    "goal_name": r[1],
                    "action": r[2],
                    "ai_response": r[3]
                }
                for r in rows
            ]

    def add_history_log(self, date_str: str, goal_name: str, action: str, ai_response: str) -> dict:
        with sqlite3.connect(self.db_file) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO history (date, goal_name, action, ai_response)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    goal_name=excluded.goal_name,
                    action=excluded.action,
                    ai_response=excluded.ai_response
                """,
                (date_str, goal_name, action, ai_response)
            )
            conn.commit()
        return {
            "date": date_str,
            "goal_name": goal_name,
            "action": action,
            "ai_response": ai_response
        }

    def calculate_streak(self) -> int:
        history = self.get_history()
        return _compute_streak_from_history(history)


class DynamoDBDatabase(DatabaseInterface):
    """
    AWS DynamoDB implementation of database layer for AWS serverless mode.
    Uses Single-Table design patterns under standard boto3 API.
    """
    def __init__(self, table_name: str = config.DYNAMODB_TABLE_NAME, region_name: str = config.AWS_REGION):
        self.table_name = table_name
        self.region_name = region_name
        self.dynamodb = boto3.resource("dynamodb", region_name=self.region_name)
        self.table = self.dynamodb.Table(self.table_name)
        self.user_pk = "USER#default"

    def get_goal(self) -> Optional[dict]:
        response = self.table.get_item(
            Key={
                "PK": self.user_pk,
                "SK": "METADATA"
            }
        )
        item = response.get("Item")
        if not item:
            return None
        return {
            "goal_name": item.get("goal_name"),
            "reminder_time": item.get("reminder_time"),
            "coaching_style": item.get("coaching_style")
        }

    def save_goal(self, goal_name: str, reminder_time: str, coaching_style: str) -> dict:
        self.table.put_item(
            Item={
                "PK": self.user_pk,
                "SK": "METADATA",
                "goal_name": goal_name,
                "reminder_time": reminder_time,
                "coaching_style": coaching_style
            }
        )
        return {
            "goal_name": goal_name,
            "reminder_time": reminder_time,
            "coaching_style": coaching_style
        }

    def get_history(self) -> List[dict]:
        response = self.table.query(
            KeyConditionExpression=Key("PK").eq(self.user_pk) & Key("SK").begins_with("HISTORY#")
        )
        items = response.get("Items", [])
        
        # Format and sort descending by date
        history = [
            {
                "date": item.get("date"),
                "goal_name": item.get("goal_name"),
                "action": item.get("action"),
                "ai_response": item.get("ai_response")
            }
            for item in items
        ]
        history.sort(key=lambda x: x["date"], reverse=True)
        return history

    def add_history_log(self, date_str: str, goal_name: str, action: str, ai_response: str) -> dict:
        self.table.put_item(
            Item={
                "PK": self.user_pk,
                "SK": f"HISTORY#{date_str}",
                "date": date_str,
                "goal_name": goal_name,
                "action": action,
                "ai_response": ai_response
            }
        )
        return {
            "date": date_str,
            "goal_name": goal_name,
            "action": action,
            "ai_response": ai_response
        }

    def calculate_streak(self) -> int:
        history = self.get_history()
        return _compute_streak_from_history(history)


def _compute_streak_from_history(history: List[dict]) -> int:
    """
    Helper to calculate current streak from a chronologically sorted history log list.
    """
    if not history:
        return 0

    today_str = datetime.date.today().isoformat()
    yesterday_str = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()

    # Map dates to actions
    history_dict = {item["date"]: item["action"] for item in history}

    # If we didn't start learning today AND yesterday, streak is currently 0
    if history_dict.get(today_str) != "Start Learning" and history_dict.get(yesterday_str) != "Start Learning":
        return 0

    # Start checking from the most recent "Start Learning" day (either today or yesterday)
    check_date = datetime.date.today() if history_dict.get(today_str) == "Start Learning" else (datetime.date.today() - datetime.timedelta(days=1))

    streak = 0
    while True:
        date_str = check_date.isoformat()
        action = history_dict.get(date_str)

        if action == "Start Learning":
            streak += 1
            check_date -= datetime.timedelta(days=1)
        elif action == "Take a Break":
            # Neutral: Skip to previous day without breaking or incrementing streak
            check_date -= datetime.timedelta(days=1)
        else:
            # Skip Today or no record breaks the streak
            break

    return streak


def get_db_client() -> DatabaseInterface:
    """
    Factory method returning the active Database client based on configurations.
    """
    if config.GOALMATE_MODE == "AWS":
        return DynamoDBDatabase()
    else:
        return SQLiteDatabase()
