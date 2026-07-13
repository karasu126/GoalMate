import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

try:
    import config
    from database import get_db_client
    from ai_generator import get_ai_client
except ImportError:
    from server import config
    from server.database import get_db_client
    from server.ai_generator import get_ai_client


app = FastAPI(
    title="GoalMate API",
    description="Unified API server for GoalMate desktop app supporting SQLite and AWS serverless modes.",
    version="1.1.0"
)

# Initialize database client factory
db = get_db_client()
ai = get_ai_client()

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
    today_status: str  # Pending, Start Learning, Take a Break, Skip Today
    history: List[HistoryItem]

# ==========================================
# API ROUTE HANDLERS
# ==========================================

@app.get("/api/goal", response_model=GoalResponse)
def get_goal():
    """
    Retrieves the current active goal configuration.
    """
    try:
        goal = db.get_goal()
        if not goal:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active goal set."
            )
        return GoalResponse(
            goal_name=goal["goal_name"],
            reminder_time=goal["reminder_time"],
            coaching_style=goal["coaching_style"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )

@app.post("/api/goal", response_model=GoalResponse)
def save_goal(goal: GoalCreate):
    """
    Upserts the active goal configuration.
    """
    try:
        saved = db.save_goal(
            goal_name=goal.goal_name,
            reminder_time=goal.reminder_time,
            coaching_style=goal.coaching_style
        )
        return GoalResponse(
            goal_name=saved["goal_name"],
            reminder_time=saved["reminder_time"],
            coaching_style=saved["coaching_style"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )

@app.post("/api/action", response_model=ActionResponse)
def post_action(req: ActionRequest):
    """
    Logs today's action, runs Bedrock generation (or template),
    saves the log, and returns updated streak stats.
    """
    try:
        # 1. Fetch active goal
        goal = db.get_goal()
        if not goal:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please configure an active goal first."
            )
        
        goal_name = goal["goal_name"]
        coaching_style = goal["coaching_style"]
        today_str = datetime.date.today().isoformat()
        
        # 2. Generate coaching response
        ai_response = ai.generate_coaching_message(
            coaching_style=coaching_style,
            action=req.action,
            goal_name=goal_name
        )
        
        # 3. Add to activity log database
        db.add_history_log(
            date_str=today_str,
            goal_name=goal_name,
            action=req.action,
            ai_response=ai_response
        )
        
        # 4. Compute updated streak
        streak = db.calculate_streak()
        
        return ActionResponse(
            date=today_str,
            goal_name=goal_name,
            action=req.action,
            ai_response=ai_response,
            streak=streak
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error logging daily action: {str(e)}"
        )

@app.get("/api/dashboard", response_model=DashboardResponse)
def get_dashboard():
    """
    Gathers active goal configuration, history log, streak, and today's status.
    """
    try:
        # 1. Get active goal configuration
        goal = db.get_goal()
        active_goal = None
        if goal:
            active_goal = GoalResponse(
                goal_name=goal["goal_name"],
                reminder_time=goal["reminder_time"],
                coaching_style=goal["coaching_style"]
            )
            
        # 2. Get today's action status
        today_str = datetime.date.today().isoformat()
        history = db.get_history()
        
        today_status = "Pending"
        for item in history:
            if item["date"] == today_str:
                today_status = item["action"]
                break
                
        # 3. Trim history log for dashboard display (limit to last 30 entries)
        history_items = [
            HistoryItem(
                date=item["date"],
                goal_name=item["goal_name"],
                action=item["action"],
                ai_response=item["ai_response"]
            )
            for item in history[:30]
        ]
        
        # 4. Compute current streak
        streak = db.calculate_streak()
        
        return DashboardResponse(
            active_goal=active_goal,
            current_streak=streak,
            today_status=today_status,
            history=history_items
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error loading dashboard: {str(e)}"
        )

@app.get("/api/history", response_model=List[HistoryItem])
def get_full_history():
    """
    Retrieves the complete daily activity history log.
    """
    try:
        history = db.get_history()
        return [
            HistoryItem(
                date=item["date"],
                goal_name=item["goal_name"],
                action=item["action"],
                ai_response=item["ai_response"]
            )
            for item in history
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching history log: {str(e)}"
        )

# Standalone execution for local testing
if __name__ == "__main__":
    import uvicorn
    # Local loopback binding for security
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
