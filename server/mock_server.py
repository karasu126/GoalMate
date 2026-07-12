import sqlite3
import datetime
import random
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

# Initialize FastAPI application
app = FastAPI(
    title="GoalMate Mock Backend",
    description="Local mock API for GoalMate desktop app simulating AWS Gateway/Lambda/Bedrock/DynamoDB",
    version="1.0.0"
)

DB_FILE = "goalmate.db"

# ==========================================
# DATABASE INITIALIZATION & CONNECTION UTILS
# ==========================================

def init_db() -> None:
    """
    Initializes the SQLite database and creates the necessary tables.
    Uses parameterized SQL to prevent injection vulnerabilities.
    """
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        
        # Table to store Goal Configuration (represents DynamoDB Goals Table)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal_name TEXT NOT NULL,
                reminder_time TEXT NOT NULL, -- Format: HH:MM
                coaching_style TEXT NOT NULL, -- Friendly, Coach, Strict, Military, Stoic
                is_active INTEGER NOT NULL DEFAULT 1
            )
        """)
        
        # Table to store Daily Activity History (represents DynamoDB History Table)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE, -- Format: YYYY-MM-DD (One action per day)
                goal_name TEXT NOT NULL,
                action TEXT NOT NULL, -- Start Learning, Take a Break, Skip Today
                ai_response TEXT NOT NULL
            )
        """)
        conn.commit()

# Call db initialization on startup
init_db()


# ==========================================
# PYDANTIC SCHEMAS (DATA VALIDATION)
# ==========================================

class GoalCreate(BaseModel):
    goal_name: str = Field(..., min_length=1, max_length=200, description="The name of the learning goal")
    reminder_time: str = Field(..., pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$", description="Daily reminder time in HH:MM format")
    coaching_style: str = Field(..., pattern=r"^(?:Friendly|Coach|Strict|Military|Stoic)$", description="AI Coaching style")

class GoalResponse(BaseModel):
    goal_name: str
    reminder_time: str
    coaching_style: str

class ActionRequest(BaseModel):
    action: str = Field(..., pattern=r"^(?:Start Learning|Take a Break|Skip Today)$", description="User daily decision action")

class ActionResponse(BaseModel):
    date: str
    goal_name: str
    action: str
    ai_response: str
    streak: int

class HistoryItem(BaseModel):
    date: str
    goal_name: str
    action: str
    ai_response: str

class DashboardResponse(BaseModel):
    active_goal: Optional[GoalResponse] = None
    current_streak: int
    today_status: str # Pending, Start Learning, Take a Break, Skip Today
    history: List[HistoryItem]


# ==========================================
# MOCK BEDROCK RESPONSE TEMPLATES
# ==========================================

MOCK_RESPONSES: Dict[str, Dict[str, List[str]]] = {
    "Friendly": {
        "Start Learning": [
            "Awesome job! Every small step counts towards your goal. Let's do this!",
            "So glad to see you showing up today! You're doing amazing.",
            "Yay! Keep that positive energy going. Have a wonderful learning session!"
        ],
        "Take a Break": [
            "That's completely fine. Rest is just as important. Take care of yourself!",
            "Take a deep breath and recharge. You've been working hard!",
            "No worries at all. Enjoy your break, and we'll catch up tomorrow!"
        ],
        "Skip Today": [
            "I understand! Sometimes we need a pause. Tomorrow is a brand new day.",
            "That's okay! Be kind to yourself today. Let's get back on track tomorrow.",
            "No pressure! Rest up today and we can tackle it together next time."
        ]
    },
    "Coach": {
        "Start Learning": [
            "Great consistency. Keep building that momentum!",
            "Success is built on daily habits. Keep pushing forward.",
            "Excellent choice. Focus on the process and the results will follow."
        ],
        "Take a Break": [
            "Rest is a critical phase of training. Recovery is where growth happens.",
            "Listen to your body. Recharge now so you can perform better tomorrow.",
            "Good call. A planned break prevents an unplanned burnout."
        ],
        "Skip Today": [
            "A temporary step back is fine, just don't make it a pattern. Re-align for tomorrow.",
            "Understandable, but make sure to commit doubly to your next session.",
            "One day skipped is a minor bump. Stay focused on the long-term game plan."
        ]
    },
    "Strict": {
        "Start Learning": [
            "Good. Showing up is the absolute minimum requirement. Now focus.",
            "Glad to see you are taking your commitments seriously today. Don't waste time.",
            "Consistency is key. Do not let distractions interrupt your session now."
        ],
        "Take a Break": [
            "A break is approved, but make sure it does not slide into procrastination.",
            "Fine. But remember: your competitors aren't resting. Double down tomorrow.",
            "Rest if you must. But do not lose the friction to get back to work tomorrow."
        ],
        "Skip Today": [
            "Skipping is a slippery slope. Write down exactly why you skipped, and resolve to make it up.",
            "An excuse is just an excuse. Tomorrow there is zero room for error.",
            "Understood, but tomorrow you must work twice as hard to stay on schedule."
        ]
    },
    "Military": {
        "Start Learning": [
            "Front and center! Time to execute the mission. No excuses, let's move!",
            "Outstanding discipline! Execute the plan and stay focused until the objective is secured.",
            "Consistency is your best armor. Attack your learning tasks with maximum effort today!"
        ],
        "Take a Break": [
            "Tactical pause authorized! Recover, regroup, and prepare for tomorrow's offensive.",
            "Rest is part of the mission lifecycle. Keep your head down and build up your stamina.",
            "Stand down temporarily, soldier. Use this time to recharge your mental battery."
        ],
        "Skip Today": [
            "Objective missed today! Fall back, analyze what went wrong, and ensure double readiness tomorrow.",
            "A skipped day is a tactical failure. Shake it off, learn from it, and execute tomorrow without fail.",
            "No excuses. Ensure this lapse does not become a habit. Back on the front lines tomorrow!"
        ]
    },
    "Stoic": {
        "Start Learning": [
            "We are what we repeatedly do. Excellence, then, is not an act, but a habit.",
            "Control your attention. You have power over your mind, not outside events. Learn now.",
            "Associate with people who are likely to improve you. Today, improve yourself through study."
        ],
        "Take a Break": [
            "The mind must be given relaxation; it will rise stronger and keener after recreation.",
            "It is not that we have a short time to live, but that we waste a lot of it. Rest wisely.",
            "Do not yield to exhaustion. Rest is natural, but let it serve to restore your purpose."
        ],
        "Skip Today": [
            "You have skipped today. Accept this as fact, do not judge it, and ensure your virtue is restored tomorrow.",
            "External things cannot hinder you unless you allow them. Acknowledge this delay and master tomorrow.",
            "The impediment to action advances action. What stands in the way becomes the way. Learn from this skip."
        ]
    }
}

def generate_mock_ai_response(style: str, action: str) -> str:
    """
    Simulates Bedrock's generation of an accountability message.
    """
    style_responses = MOCK_RESPONSES.get(style, MOCK_RESPONSES["Friendly"])
    action_responses = style_responses.get(action, style_responses["Start Learning"])
    return random.choice(action_responses)


# ==========================================
# STREAK CALCULATION LOGIC
# ==========================================

def calculate_current_streak(conn: sqlite3.Connection) -> int:
    """
    Calculates the current streak of consecutive days where 'Start Learning' was selected.
    The streak continues if 'Start Learning' was done today or yesterday, and increments
    backward for each consecutive day with 'Start Learning'.
    """
    cursor = conn.cursor()
    # Fetch all dates and actions ordered by date descending
    cursor.execute("SELECT date, action FROM history ORDER BY date DESC")
    rows = cursor.fetchall()
    
    if not rows:
        return 0
        
    today_str = datetime.date.today().isoformat()
    yesterday_str = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    
    # Map dates to actions
    history_dict = {row[0]: row[1] for row in rows}
    
    # Check if the streak is active (meaning today or yesterday has a 'Start Learning')
    has_today = history_dict.get(today_str) == "Start Learning"
    has_yesterday = history_dict.get(yesterday_str) == "Start Learning"
    
    # If today was 'Take a Break' or 'Skip Today', check yesterday to see if we can maintain the streak
    # Otherwise, if today is pending, check yesterday.
    current_date = datetime.date.today()
    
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


# ==========================================
# API ENDPOINTS
# ==========================================

@app.get("/api/goal", response_model=GoalResponse)
def get_goal():
    """
    Retrieves the current active goal configuration.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT goal_name, reminder_time, coaching_style FROM goals WHERE is_active = 1 LIMIT 1"
            )
            row = cursor.fetchone()
            
            if not row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No active goal set."
                )
                
            return GoalResponse(
                goal_name=row[0],
                reminder_time=row[1],
                coaching_style=row[2]
            )
    except sqlite3.Error as e:
        # Prevent database structural leakage
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred."
        )

@app.post("/api/goal", response_model=GoalResponse)
def save_goal(goal: GoalCreate):
    """
    Upserts the active goal configuration.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            # Deactivate any existing goals
            cursor.execute("UPDATE goals SET is_active = 0")
            # Insert the new active goal
            cursor.execute(
                "INSERT INTO goals (goal_name, reminder_time, coaching_style, is_active) VALUES (?, ?, ?, 1)",
                (goal.goal_name, goal.reminder_time, goal.coaching_style)
            )
            conn.commit()
            return GoalResponse(
                goal_name=goal.goal_name,
                reminder_time=goal.reminder_time,
                coaching_style=goal.coaching_style
            )
    except sqlite3.Error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while saving goal."
        )

@app.post("/api/action", response_model=ActionResponse)
def post_action(req: ActionRequest):
    """
    Logs today's action, triggers the Bedrock response simulator,
    saves the log in the database, and returns the updated stats.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            
            # 1. Fetch active goal
            cursor.execute(
                "SELECT goal_name, coaching_style FROM goals WHERE is_active = 1 LIMIT 1"
            )
            goal_row = cursor.fetchone()
            if not goal_row:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Please configure an active goal first."
                )
            
            goal_name, coaching_style = goal_row[0], goal_row[1]
            today_str = datetime.date.today().isoformat()
            
            # 2. Generate simulated AI response
            ai_response = generate_mock_ai_response(coaching_style, req.action)
            
            # 3. Log action (insert or replace if user updates their decision today)
            cursor.execute(
                """
                INSERT INTO history (date, goal_name, action, ai_response)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    goal_name=excluded.goal_name,
                    action=excluded.action,
                    ai_response=excluded.ai_response
                """,
                (today_str, goal_name, req.action, ai_response)
            )
            conn.commit()
            
            # 4. Calculate updated streak
            streak = calculate_current_streak(conn)
            
            return ActionResponse(
                date=today_str,
                goal_name=goal_name,
                action=req.action,
                ai_response=ai_response,
                streak=streak
            )
    except sqlite3.Error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while recording daily action."
        )

@app.get("/api/dashboard", response_model=DashboardResponse)
def get_dashboard():
    """
    Gathers active goal configuration, history log, streak, and today's status
    for the main desktop dashboard UI.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            
            # 1. Get active goal
            cursor.execute(
                "SELECT goal_name, reminder_time, coaching_style FROM goals WHERE is_active = 1 LIMIT 1"
            )
            goal_row = cursor.fetchone()
            active_goal = None
            if goal_row:
                active_goal = GoalResponse(
                    goal_name=goal_row[0],
                    reminder_time=goal_row[1],
                    coaching_style=goal_row[2]
                )
                
            # 2. Get today's action status
            today_str = datetime.date.today().isoformat()
            cursor.execute("SELECT action FROM history WHERE date = ?", (today_str,))
            today_row = cursor.fetchone()
            today_status = today_row[0] if today_row else "Pending"
            
            # 3. Get history log (limit to last 30 entries for dashboard)
            cursor.execute(
                "SELECT date, goal_name, action, ai_response FROM history ORDER BY date DESC LIMIT 30"
            )
            history_rows = cursor.fetchall()
            history = [
                HistoryItem(date=r[0], goal_name=r[1], action=r[2], ai_response=r[3])
                for r in history_rows
            ]
            
            # 4. Calculate current streak
            streak = calculate_current_streak(conn)
            
            return DashboardResponse(
                active_goal=active_goal,
                current_streak=streak,
                today_status=today_status,
                history=history
            )
    except sqlite3.Error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while loading dashboard."
        )

@app.get("/api/history", response_model=List[HistoryItem])
def get_full_history():
    """
    Retrieves the complete daily activity history log.
    """
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT date, goal_name, action, ai_response FROM history ORDER BY date DESC"
            )
            rows = cursor.fetchall()
            return [
                HistoryItem(date=r[0], goal_name=r[1], action=r[2], ai_response=r[3])
                for r in rows
            ]
    except sqlite3.Error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred while fetching history."
        )

# For running local standalone testing
if __name__ == "__main__":
    import uvicorn
    # Enforce localhost/127.0.0.1 binding as per security requirements (not 0.0.0.0)
    uvicorn.run("mock_server:app", host="127.0.0.1", port=8000, reload=True)
