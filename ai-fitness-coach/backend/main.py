"""
AI Fitness Coach - FastAPI Backend Application
Main application file with all API endpoints.
"""

from datetime import datetime, date, timedelta
from typing import Optional
import json
import logging

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from config import config
from database import (
    get_db, init_db, User, UserGoal, FitnessData,
    TrainingPlan, Workout, AIInteraction
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AI Fitness Coach API",
    description="Backend API for AI-powered fitness coaching application",
    version="1.0.0"
)

# Configure CORS for Electron frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============== Pydantic Models ==============

class UserCreate(BaseModel):
    name: str
    age: int
    sex: str
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    garmin_email: Optional[str] = None
    garmin_password: Optional[str] = None
    calendar_url: Optional[str] = None
    calendar_username: Optional[str] = None
    calendar_password: Optional[str] = None


class UserUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    sex: Optional[str] = None
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    garmin_email: Optional[str] = None
    garmin_password: Optional[str] = None
    calendar_url: Optional[str] = None
    calendar_username: Optional[str] = None
    calendar_password: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    name: str
    age: int
    sex: str
    weight_kg: Optional[float]
    height_cm: Optional[float]
    created_at: datetime
    has_garmin: bool
    has_calendar: bool

    class Config:
        from_attributes = True


class GoalCreate(BaseModel):
    user_id: int
    goal_type: str
    target_description: str
    target_date: Optional[date] = None
    current_fitness_level: str
    available_hours_per_week: float
    preferred_activities: list[str] = []
    available_equipment: list[str] = []
    injuries_limitations: Optional[str] = None


class GoalUpdate(BaseModel):
    goal_type: Optional[str] = None
    target_description: Optional[str] = None
    target_date: Optional[date] = None
    current_fitness_level: Optional[str] = None
    available_hours_per_week: Optional[float] = None
    preferred_activities: Optional[list[str]] = None
    available_equipment: Optional[list[str]] = None
    injuries_limitations: Optional[str] = None
    is_active: Optional[bool] = None


class GoalResponse(BaseModel):
    id: int
    user_id: int
    goal_type: str
    target_description: str
    target_date: Optional[date]
    current_fitness_level: str
    available_hours_per_week: float
    preferred_activities: list[str]
    available_equipment: list[str]
    injuries_limitations: Optional[str]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class FitnessDataCreate(BaseModel):
    user_id: int
    date: date
    activity_type: Optional[str] = None
    duration_minutes: Optional[int] = None
    distance_km: Optional[float] = None
    avg_heart_rate: Optional[int] = None
    max_heart_rate: Optional[int] = None
    calories: Optional[int] = None
    elevation_gain_m: Optional[float] = None
    perceived_effort: Optional[int] = Field(None, ge=1, le=10)
    sleep_hours: Optional[float] = None
    resting_heart_rate: Optional[int] = None
    hrv: Optional[float] = None
    stress_score: Optional[int] = None
    steps: Optional[int] = None
    active_minutes: Optional[int] = None


class FitnessDataResponse(BaseModel):
    id: int
    user_id: int
    date: date
    activity_type: Optional[str]
    duration_minutes: Optional[int]
    distance_km: Optional[float]
    avg_heart_rate: Optional[int]
    max_heart_rate: Optional[int]
    calories: Optional[int]
    elevation_gain_m: Optional[float]
    perceived_effort: Optional[int]
    sleep_hours: Optional[float]
    resting_heart_rate: Optional[int]
    hrv: Optional[float]
    stress_score: Optional[int]
    steps: Optional[int]
    active_minutes: Optional[int]
    synced_from: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class PlanGenerateRequest(BaseModel):
    user_id: int
    goal_id: int
    duration_weeks: int = 4


class PlanAdjustRequest(BaseModel):
    reason: str
    specific_request: Optional[str] = None


class PlanResponse(BaseModel):
    id: int
    user_id: int
    plan_name: str
    start_date: date
    end_date: date
    goal_id: Optional[int]
    ai_rationale: Optional[str]
    status: str
    created_at: datetime
    workouts: list = []

    class Config:
        from_attributes = True


class WorkoutResponse(BaseModel):
    id: int
    plan_id: Optional[int]
    user_id: int
    scheduled_date: date
    workout_type: str
    workout_description: str
    duration_minutes: int
    intensity: str
    specific_instructions: Optional[str]
    target_heart_rate_zone: Optional[str]
    completed: bool
    actual_duration_minutes: Optional[int]
    actual_perceived_effort: Optional[int]
    notes: Optional[str]
    synced_to_calendar: bool
    created_at: datetime

    class Config:
        from_attributes = True


class WorkoutCompleteRequest(BaseModel):
    actual_duration_minutes: Optional[int] = None
    actual_perceived_effort: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None


class WorkoutFeedbackRequest(BaseModel):
    perceived_effort: int = Field(..., ge=1, le=10)
    notes: Optional[str] = None
    felt_good: bool = True


class ChatRequest(BaseModel):
    user_id: int
    message: str


class ChatResponse(BaseModel):
    response: str
    interaction_id: int


class AnalyzeRequest(BaseModel):
    user_id: int
    days: int = 7


class GarminSyncRequest(BaseModel):
    user_id: int
    days: int = 30


class CalendarSyncRequest(BaseModel):
    user_id: int
    workout_ids: Optional[list[int]] = None


# ============== Startup Event ==============

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized successfully!")

    # Validate configuration
    missing = config.validate()
    if missing:
        logger.warning(f"Missing configuration: {missing}")


# ============== User Endpoints ==============

@app.post("/api/users", response_model=UserResponse)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Create a new user."""
    db_user = User(
        name=user.name,
        age=user.age,
        sex=user.sex,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        garmin_email=user.garmin_email,
        garmin_password_encrypted=user.garmin_password,  # TODO: Encrypt
        calendar_url=user.calendar_url,
        calendar_username=user.calendar_username,
        calendar_password_encrypted=user.calendar_password,  # TODO: Encrypt
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return UserResponse(
        id=db_user.id,
        name=db_user.name,
        age=db_user.age,
        sex=db_user.sex,
        weight_kg=db_user.weight_kg,
        height_cm=db_user.height_cm,
        created_at=db_user.created_at,
        has_garmin=bool(db_user.garmin_email),
        has_calendar=bool(db_user.calendar_url),
    )


@app.get("/api/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: Session = Depends(get_db)):
    """Get user by ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse(
        id=user.id,
        name=user.name,
        age=user.age,
        sex=user.sex,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        created_at=user.created_at,
        has_garmin=bool(user.garmin_email),
        has_calendar=bool(user.calendar_url),
    )


@app.put("/api/users/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user_update: UserUpdate, db: Session = Depends(get_db)):
    """Update user profile."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_update.model_dump(exclude_unset=True)

    # Handle password fields specially
    if "garmin_password" in update_data:
        user.garmin_password_encrypted = update_data.pop("garmin_password")
    if "calendar_password" in update_data:
        user.calendar_password_encrypted = update_data.pop("calendar_password")

    for field, value in update_data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return UserResponse(
        id=user.id,
        name=user.name,
        age=user.age,
        sex=user.sex,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        created_at=user.created_at,
        has_garmin=bool(user.garmin_email),
        has_calendar=bool(user.calendar_url),
    )


# ============== Goal Endpoints ==============

@app.post("/api/goals", response_model=GoalResponse)
async def create_goal(goal: GoalCreate, db: Session = Depends(get_db)):
    """Create a new goal for a user."""
    # Verify user exists
    user = db.query(User).filter(User.id == goal.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db_goal = UserGoal(
        user_id=goal.user_id,
        goal_type=goal.goal_type,
        target_description=goal.target_description,
        target_date=goal.target_date,
        current_fitness_level=goal.current_fitness_level,
        available_hours_per_week=goal.available_hours_per_week,
        preferred_activities=json.dumps(goal.preferred_activities),
        available_equipment=json.dumps(goal.available_equipment),
        injuries_limitations=goal.injuries_limitations,
    )
    db.add(db_goal)
    db.commit()
    db.refresh(db_goal)

    return GoalResponse(
        id=db_goal.id,
        user_id=db_goal.user_id,
        goal_type=db_goal.goal_type,
        target_description=db_goal.target_description,
        target_date=db_goal.target_date,
        current_fitness_level=db_goal.current_fitness_level,
        available_hours_per_week=db_goal.available_hours_per_week,
        preferred_activities=db_goal.preferred_activities_list,
        available_equipment=db_goal.available_equipment_list,
        injuries_limitations=db_goal.injuries_limitations,
        is_active=db_goal.is_active,
        created_at=db_goal.created_at,
    )


@app.get("/api/goals/{user_id}", response_model=list[GoalResponse])
async def get_user_goals(user_id: int, active_only: bool = False, db: Session = Depends(get_db)):
    """Get all goals for a user."""
    query = db.query(UserGoal).filter(UserGoal.user_id == user_id)
    if active_only:
        query = query.filter(UserGoal.is_active == True)

    goals = query.order_by(UserGoal.created_at.desc()).all()

    return [
        GoalResponse(
            id=g.id,
            user_id=g.user_id,
            goal_type=g.goal_type,
            target_description=g.target_description,
            target_date=g.target_date,
            current_fitness_level=g.current_fitness_level,
            available_hours_per_week=g.available_hours_per_week,
            preferred_activities=g.preferred_activities_list,
            available_equipment=g.available_equipment_list,
            injuries_limitations=g.injuries_limitations,
            is_active=g.is_active,
            created_at=g.created_at,
        )
        for g in goals
    ]


@app.put("/api/goals/{goal_id}", response_model=GoalResponse)
async def update_goal(goal_id: int, goal_update: GoalUpdate, db: Session = Depends(get_db)):
    """Update a goal."""
    goal = db.query(UserGoal).filter(UserGoal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    update_data = goal_update.model_dump(exclude_unset=True)

    # Handle list fields specially
    if "preferred_activities" in update_data:
        goal.preferred_activities = json.dumps(update_data.pop("preferred_activities"))
    if "available_equipment" in update_data:
        goal.available_equipment = json.dumps(update_data.pop("available_equipment"))

    for field, value in update_data.items():
        setattr(goal, field, value)

    db.commit()
    db.refresh(goal)

    return GoalResponse(
        id=goal.id,
        user_id=goal.user_id,
        goal_type=goal.goal_type,
        target_description=goal.target_description,
        target_date=goal.target_date,
        current_fitness_level=goal.current_fitness_level,
        available_hours_per_week=goal.available_hours_per_week,
        preferred_activities=goal.preferred_activities_list,
        available_equipment=goal.available_equipment_list,
        injuries_limitations=goal.injuries_limitations,
        is_active=goal.is_active,
        created_at=goal.created_at,
    )


# ============== Fitness Data Endpoints ==============

@app.post("/api/fitness/sync/garmin")
async def sync_garmin(request: GarminSyncRequest, db: Session = Depends(get_db)):
    """Trigger Garmin data sync."""
    from garmin_sync import GarminSync

    user = db.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.garmin_email or not user.garmin_password_encrypted:
        raise HTTPException(status_code=400, detail="Garmin credentials not configured")

    try:
        garmin = GarminSync(user.garmin_email, user.garmin_password_encrypted)
        activities = garmin.sync_activities(db, user.id, days=request.days)
        daily_stats = garmin.sync_daily_stats(db, user.id, days=request.days)

        return {
            "success": True,
            "activities_synced": len(activities),
            "days_synced": len(daily_stats),
        }
    except Exception as e:
        logger.error(f"Garmin sync failed: {e}")
        raise HTTPException(status_code=500, detail=f"Garmin sync failed: {str(e)}")


@app.get("/api/fitness/{user_id}", response_model=list[FitnessDataResponse])
async def get_fitness_data(
    user_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db)
):
    """Get fitness data for a user within a date range."""
    query = db.query(FitnessData).filter(FitnessData.user_id == user_id)

    if start_date:
        query = query.filter(FitnessData.date >= start_date)
    if end_date:
        query = query.filter(FitnessData.date <= end_date)

    data = query.order_by(FitnessData.date.desc()).all()

    return [
        FitnessDataResponse(
            id=d.id,
            user_id=d.user_id,
            date=d.date,
            activity_type=d.activity_type,
            duration_minutes=d.duration_minutes,
            distance_km=d.distance_km,
            avg_heart_rate=d.avg_heart_rate,
            max_heart_rate=d.max_heart_rate,
            calories=d.calories,
            elevation_gain_m=d.elevation_gain_m,
            perceived_effort=d.perceived_effort,
            sleep_hours=d.sleep_hours,
            resting_heart_rate=d.resting_heart_rate,
            hrv=d.hrv,
            stress_score=d.stress_score,
            steps=d.steps,
            active_minutes=d.active_minutes,
            synced_from=d.synced_from,
            created_at=d.created_at,
        )
        for d in data
    ]


@app.post("/api/fitness/manual", response_model=FitnessDataResponse)
async def add_manual_fitness_data(data: FitnessDataCreate, db: Session = Depends(get_db)):
    """Manually add fitness data."""
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db_data = FitnessData(
        user_id=data.user_id,
        date=data.date,
        activity_type=data.activity_type,
        duration_minutes=data.duration_minutes,
        distance_km=data.distance_km,
        avg_heart_rate=data.avg_heart_rate,
        max_heart_rate=data.max_heart_rate,
        calories=data.calories,
        elevation_gain_m=data.elevation_gain_m,
        perceived_effort=data.perceived_effort,
        sleep_hours=data.sleep_hours,
        resting_heart_rate=data.resting_heart_rate,
        hrv=data.hrv,
        stress_score=data.stress_score,
        steps=data.steps,
        active_minutes=data.active_minutes,
        synced_from="manual",
    )
    db.add(db_data)
    db.commit()
    db.refresh(db_data)

    return FitnessDataResponse(
        id=db_data.id,
        user_id=db_data.user_id,
        date=db_data.date,
        activity_type=db_data.activity_type,
        duration_minutes=db_data.duration_minutes,
        distance_km=db_data.distance_km,
        avg_heart_rate=db_data.avg_heart_rate,
        max_heart_rate=db_data.max_heart_rate,
        calories=db_data.calories,
        elevation_gain_m=db_data.elevation_gain_m,
        perceived_effort=db_data.perceived_effort,
        sleep_hours=db_data.sleep_hours,
        resting_heart_rate=db_data.resting_heart_rate,
        hrv=db_data.hrv,
        stress_score=db_data.stress_score,
        steps=db_data.steps,
        active_minutes=db_data.active_minutes,
        synced_from=db_data.synced_from,
        created_at=db_data.created_at,
    )


# ============== Training Plan Endpoints ==============

@app.post("/api/plans/generate", response_model=PlanResponse)
async def generate_plan(request: PlanGenerateRequest, db: Session = Depends(get_db)):
    """Generate a new AI training plan."""
    from ai_coach import AICoach
    from calendar_sync import CalendarSync

    # Get user and goal
    user = db.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    goal = db.query(UserGoal).filter(UserGoal.id == request.goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    # Get recent fitness data
    thirty_days_ago = date.today() - timedelta(days=30)
    fitness_data = db.query(FitnessData).filter(
        FitnessData.user_id == request.user_id,
        FitnessData.date >= thirty_days_ago
    ).all()

    # Get calendar conflicts if configured
    calendar_events = []
    if user.calendar_url:
        try:
            calendar = CalendarSync(
                user.calendar_url,
                user.calendar_username,
                user.calendar_password_encrypted
            )
            start = date.today()
            end = start + timedelta(weeks=request.duration_weeks)
            calendar_events = calendar.get_calendar_events(start, end)
        except Exception as e:
            logger.warning(f"Could not fetch calendar events: {e}")

    # Generate plan with AI
    coach = AICoach()

    user_profile = {
        "name": user.name,
        "age": user.age,
        "sex": user.sex,
        "weight_kg": user.weight_kg,
        "height_cm": user.height_cm,
    }

    goal_data = {
        "goal_type": goal.goal_type,
        "target_description": goal.target_description,
        "target_date": goal.target_date.isoformat() if goal.target_date else None,
        "current_fitness_level": goal.current_fitness_level,
        "available_hours_per_week": goal.available_hours_per_week,
        "preferred_activities": goal.preferred_activities_list,
        "available_equipment": goal.available_equipment_list,
        "injuries_limitations": goal.injuries_limitations,
    }

    fitness_summary = [
        {
            "date": d.date.isoformat(),
            "activity_type": d.activity_type,
            "duration_minutes": d.duration_minutes,
            "distance_km": d.distance_km,
            "avg_heart_rate": d.avg_heart_rate,
            "perceived_effort": d.perceived_effort,
            "sleep_hours": d.sleep_hours,
            "resting_heart_rate": d.resting_heart_rate,
            "hrv": d.hrv,
        }
        for d in fitness_data
    ]

    plan_result = coach.generate_training_plan(
        user_profile=user_profile,
        goal=goal_data,
        fitness_data=fitness_summary,
        calendar_conflicts=calendar_events,
        duration_weeks=request.duration_weeks,
        db=db,
        user_id=request.user_id,
    )

    # Create training plan in database
    start_date = date.today()
    end_date = start_date + timedelta(weeks=request.duration_weeks)

    db_plan = TrainingPlan(
        user_id=request.user_id,
        plan_name=plan_result.get("plan_name", f"Training Plan - {goal.goal_type}"),
        start_date=start_date,
        end_date=end_date,
        goal_id=request.goal_id,
        ai_rationale=plan_result.get("rationale", ""),
        status="active",
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)

    # Create workouts from plan
    workouts_data = plan_result.get("workouts", [])
    created_workouts = []

    for w in workouts_data:
        workout_date = w.get("date")
        if isinstance(workout_date, str):
            workout_date = date.fromisoformat(workout_date)

        db_workout = Workout(
            plan_id=db_plan.id,
            user_id=request.user_id,
            scheduled_date=workout_date,
            workout_type=w.get("type", "workout"),
            workout_description=w.get("description", ""),
            duration_minutes=w.get("duration_minutes", 30),
            intensity=w.get("intensity", "moderate"),
            specific_instructions=w.get("instructions", ""),
            target_heart_rate_zone=w.get("heart_rate_zone"),
        )
        db.add(db_workout)
        created_workouts.append(db_workout)

    db.commit()

    return PlanResponse(
        id=db_plan.id,
        user_id=db_plan.user_id,
        plan_name=db_plan.plan_name,
        start_date=db_plan.start_date,
        end_date=db_plan.end_date,
        goal_id=db_plan.goal_id,
        ai_rationale=db_plan.ai_rationale,
        status=db_plan.status,
        created_at=db_plan.created_at,
        workouts=[
            {
                "id": w.id,
                "scheduled_date": w.scheduled_date.isoformat(),
                "workout_type": w.workout_type,
                "workout_description": w.workout_description,
                "duration_minutes": w.duration_minutes,
                "intensity": w.intensity,
            }
            for w in created_workouts
        ],
    )


@app.get("/api/plans/{plan_id}", response_model=PlanResponse)
async def get_plan(plan_id: int, db: Session = Depends(get_db)):
    """Get a specific training plan with workouts."""
    plan = db.query(TrainingPlan).filter(TrainingPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    workouts = db.query(Workout).filter(Workout.plan_id == plan_id).order_by(Workout.scheduled_date).all()

    return PlanResponse(
        id=plan.id,
        user_id=plan.user_id,
        plan_name=plan.plan_name,
        start_date=plan.start_date,
        end_date=plan.end_date,
        goal_id=plan.goal_id,
        ai_rationale=plan.ai_rationale,
        status=plan.status,
        created_at=plan.created_at,
        workouts=[
            {
                "id": w.id,
                "scheduled_date": w.scheduled_date.isoformat(),
                "workout_type": w.workout_type,
                "workout_description": w.workout_description,
                "duration_minutes": w.duration_minutes,
                "intensity": w.intensity,
                "specific_instructions": w.specific_instructions,
                "completed": w.completed,
            }
            for w in workouts
        ],
    )


@app.get("/api/plans/active/{user_id}", response_model=Optional[PlanResponse])
async def get_active_plan(user_id: int, db: Session = Depends(get_db)):
    """Get the active training plan for a user."""
    plan = db.query(TrainingPlan).filter(
        TrainingPlan.user_id == user_id,
        TrainingPlan.status == "active"
    ).order_by(TrainingPlan.created_at.desc()).first()

    if not plan:
        return None

    workouts = db.query(Workout).filter(Workout.plan_id == plan.id).order_by(Workout.scheduled_date).all()

    return PlanResponse(
        id=plan.id,
        user_id=plan.user_id,
        plan_name=plan.plan_name,
        start_date=plan.start_date,
        end_date=plan.end_date,
        goal_id=plan.goal_id,
        ai_rationale=plan.ai_rationale,
        status=plan.status,
        created_at=plan.created_at,
        workouts=[
            {
                "id": w.id,
                "scheduled_date": w.scheduled_date.isoformat(),
                "workout_type": w.workout_type,
                "workout_description": w.workout_description,
                "duration_minutes": w.duration_minutes,
                "intensity": w.intensity,
                "specific_instructions": w.specific_instructions,
                "completed": w.completed,
            }
            for w in workouts
        ],
    )


@app.put("/api/plans/{plan_id}/adjust", response_model=PlanResponse)
async def adjust_plan(plan_id: int, request: PlanAdjustRequest, db: Session = Depends(get_db)):
    """Request AI adjustment to a training plan."""
    from ai_coach import AICoach

    plan = db.query(TrainingPlan).filter(TrainingPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    user = db.query(User).filter(User.id == plan.user_id).first()
    workouts = db.query(Workout).filter(Workout.plan_id == plan_id).all()

    # Get recent fitness data
    seven_days_ago = date.today() - timedelta(days=7)
    recent_fitness = db.query(FitnessData).filter(
        FitnessData.user_id == plan.user_id,
        FitnessData.date >= seven_days_ago
    ).all()

    coach = AICoach()

    current_plan = {
        "plan_name": plan.plan_name,
        "start_date": plan.start_date.isoformat(),
        "end_date": plan.end_date.isoformat(),
        "workouts": [
            {
                "date": w.scheduled_date.isoformat(),
                "type": w.workout_type,
                "description": w.workout_description,
                "duration_minutes": w.duration_minutes,
                "intensity": w.intensity,
                "completed": w.completed,
                "actual_effort": w.actual_perceived_effort,
            }
            for w in workouts
        ],
    }

    recent_performance = [
        {
            "date": d.date.isoformat(),
            "activity_type": d.activity_type,
            "duration_minutes": d.duration_minutes,
            "perceived_effort": d.perceived_effort,
            "sleep_hours": d.sleep_hours,
            "resting_heart_rate": d.resting_heart_rate,
            "hrv": d.hrv,
        }
        for d in recent_fitness
    ]

    adjusted = coach.adjust_plan(
        current_plan=current_plan,
        recent_performance=recent_performance,
        reason=request.reason,
        specific_request=request.specific_request,
        db=db,
        user_id=plan.user_id,
    )

    # Update workouts based on adjustment
    new_workouts = adjusted.get("workouts", [])

    # Delete future uncompleted workouts
    today = date.today()
    db.query(Workout).filter(
        Workout.plan_id == plan_id,
        Workout.scheduled_date >= today,
        Workout.completed == False
    ).delete()

    # Add new workouts
    for w in new_workouts:
        workout_date = w.get("date")
        if isinstance(workout_date, str):
            workout_date = date.fromisoformat(workout_date)

        if workout_date >= today:
            db_workout = Workout(
                plan_id=plan_id,
                user_id=plan.user_id,
                scheduled_date=workout_date,
                workout_type=w.get("type", "workout"),
                workout_description=w.get("description", ""),
                duration_minutes=w.get("duration_minutes", 30),
                intensity=w.get("intensity", "moderate"),
                specific_instructions=w.get("instructions", ""),
                target_heart_rate_zone=w.get("heart_rate_zone"),
            )
            db.add(db_workout)

    # Update plan rationale
    plan.ai_rationale = (plan.ai_rationale or "") + f"\n\nAdjustment ({date.today()}): {adjusted.get('rationale', '')}"

    db.commit()

    # Fetch updated workouts
    updated_workouts = db.query(Workout).filter(Workout.plan_id == plan_id).order_by(Workout.scheduled_date).all()

    return PlanResponse(
        id=plan.id,
        user_id=plan.user_id,
        plan_name=plan.plan_name,
        start_date=plan.start_date,
        end_date=plan.end_date,
        goal_id=plan.goal_id,
        ai_rationale=plan.ai_rationale,
        status=plan.status,
        created_at=plan.created_at,
        workouts=[
            {
                "id": w.id,
                "scheduled_date": w.scheduled_date.isoformat(),
                "workout_type": w.workout_type,
                "workout_description": w.workout_description,
                "duration_minutes": w.duration_minutes,
                "intensity": w.intensity,
                "completed": w.completed,
            }
            for w in updated_workouts
        ],
    )


# ============== Workout Endpoints ==============

@app.get("/api/workouts/{user_id}/upcoming", response_model=list[WorkoutResponse])
async def get_upcoming_workouts(
    user_id: int,
    days: int = Query(default=7, ge=1, le=30),
    db: Session = Depends(get_db)
):
    """Get upcoming workouts for a user."""
    end_date = date.today() + timedelta(days=days)

    workouts = db.query(Workout).filter(
        Workout.user_id == user_id,
        Workout.scheduled_date >= date.today(),
        Workout.scheduled_date <= end_date
    ).order_by(Workout.scheduled_date).all()

    return [
        WorkoutResponse(
            id=w.id,
            plan_id=w.plan_id,
            user_id=w.user_id,
            scheduled_date=w.scheduled_date,
            workout_type=w.workout_type,
            workout_description=w.workout_description,
            duration_minutes=w.duration_minutes,
            intensity=w.intensity,
            specific_instructions=w.specific_instructions,
            target_heart_rate_zone=w.target_heart_rate_zone,
            completed=w.completed,
            actual_duration_minutes=w.actual_duration_minutes,
            actual_perceived_effort=w.actual_perceived_effort,
            notes=w.notes,
            synced_to_calendar=w.synced_to_calendar,
            created_at=w.created_at,
        )
        for w in workouts
    ]


@app.put("/api/workouts/{workout_id}/complete", response_model=WorkoutResponse)
async def complete_workout(
    workout_id: int,
    request: WorkoutCompleteRequest,
    db: Session = Depends(get_db)
):
    """Mark a workout as complete."""
    workout = db.query(Workout).filter(Workout.id == workout_id).first()
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")

    workout.completed = True
    workout.actual_duration_minutes = request.actual_duration_minutes
    workout.actual_perceived_effort = request.actual_perceived_effort
    workout.notes = request.notes

    db.commit()
    db.refresh(workout)

    return WorkoutResponse(
        id=workout.id,
        plan_id=workout.plan_id,
        user_id=workout.user_id,
        scheduled_date=workout.scheduled_date,
        workout_type=workout.workout_type,
        workout_description=workout.workout_description,
        duration_minutes=workout.duration_minutes,
        intensity=workout.intensity,
        specific_instructions=workout.specific_instructions,
        target_heart_rate_zone=workout.target_heart_rate_zone,
        completed=workout.completed,
        actual_duration_minutes=workout.actual_duration_minutes,
        actual_perceived_effort=workout.actual_perceived_effort,
        notes=workout.notes,
        synced_to_calendar=workout.synced_to_calendar,
        created_at=workout.created_at,
    )


@app.post("/api/workouts/{workout_id}/feedback", response_model=WorkoutResponse)
async def add_workout_feedback(
    workout_id: int,
    request: WorkoutFeedbackRequest,
    db: Session = Depends(get_db)
):
    """Add feedback to a workout."""
    workout = db.query(Workout).filter(Workout.id == workout_id).first()
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")

    workout.actual_perceived_effort = request.perceived_effort
    if request.notes:
        workout.notes = (workout.notes or "") + f"\nFeedback: {request.notes}"

    db.commit()
    db.refresh(workout)

    return WorkoutResponse(
        id=workout.id,
        plan_id=workout.plan_id,
        user_id=workout.user_id,
        scheduled_date=workout.scheduled_date,
        workout_type=workout.workout_type,
        workout_description=workout.workout_description,
        duration_minutes=workout.duration_minutes,
        intensity=workout.intensity,
        specific_instructions=workout.specific_instructions,
        target_heart_rate_zone=workout.target_heart_rate_zone,
        completed=workout.completed,
        actual_duration_minutes=workout.actual_duration_minutes,
        actual_perceived_effort=workout.actual_perceived_effort,
        notes=workout.notes,
        synced_to_calendar=workout.synced_to_calendar,
        created_at=workout.created_at,
    )


# ============== Calendar Endpoints ==============

@app.post("/api/calendar/sync")
async def sync_calendar(request: CalendarSyncRequest, db: Session = Depends(get_db)):
    """Sync workouts to Apple Calendar."""
    from calendar_sync import CalendarSync

    user = db.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.calendar_url:
        raise HTTPException(status_code=400, detail="Calendar not configured")

    try:
        calendar = CalendarSync(
            user.calendar_url,
            user.calendar_username,
            user.calendar_password_encrypted
        )

        # Get workouts to sync
        if request.workout_ids:
            workouts = db.query(Workout).filter(Workout.id.in_(request.workout_ids)).all()
        else:
            # Sync all future unsynced workouts
            workouts = db.query(Workout).filter(
                Workout.user_id == request.user_id,
                Workout.scheduled_date >= date.today(),
                Workout.synced_to_calendar == False
            ).all()

        synced_count = 0
        for workout in workouts:
            event_id = calendar.create_workout_event(workout)
            if event_id:
                workout.synced_to_calendar = True
                workout.calendar_event_id = event_id
                synced_count += 1

        db.commit()

        return {
            "success": True,
            "workouts_synced": synced_count,
        }
    except Exception as e:
        logger.error(f"Calendar sync failed: {e}")
        raise HTTPException(status_code=500, detail=f"Calendar sync failed: {str(e)}")


@app.get("/api/calendar/conflicts")
async def get_calendar_conflicts(
    user_id: int,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db)
):
    """Check for scheduling conflicts in calendar."""
    from calendar_sync import CalendarSync

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.calendar_url:
        return {"conflicts": [], "message": "Calendar not configured"}

    try:
        calendar = CalendarSync(
            user.calendar_url,
            user.calendar_username,
            user.calendar_password_encrypted
        )

        events = calendar.get_calendar_events(start_date, end_date)

        return {
            "conflicts": events,
            "count": len(events),
        }
    except Exception as e:
        logger.error(f"Failed to check calendar: {e}")
        return {"conflicts": [], "error": str(e)}


# ============== AI Coach Endpoints ==============

@app.post("/api/coach/chat", response_model=ChatResponse)
async def chat_with_coach(request: ChatRequest, db: Session = Depends(get_db)):
    """Chat with the AI coach."""
    from ai_coach import AICoach

    user = db.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get context data
    active_plan = db.query(TrainingPlan).filter(
        TrainingPlan.user_id == request.user_id,
        TrainingPlan.status == "active"
    ).first()

    recent_workouts = db.query(Workout).filter(
        Workout.user_id == request.user_id,
        Workout.scheduled_date >= date.today() - timedelta(days=7)
    ).all()

    recent_fitness = db.query(FitnessData).filter(
        FitnessData.user_id == request.user_id,
        FitnessData.date >= date.today() - timedelta(days=7)
    ).all()

    active_goal = db.query(UserGoal).filter(
        UserGoal.user_id == request.user_id,
        UserGoal.is_active == True
    ).first()

    context = {
        "user": {
            "name": user.name,
            "age": user.age,
            "sex": user.sex,
        },
        "active_plan": {
            "name": active_plan.plan_name if active_plan else None,
            "end_date": active_plan.end_date.isoformat() if active_plan else None,
        },
        "active_goal": {
            "type": active_goal.goal_type if active_goal else None,
            "description": active_goal.target_description if active_goal else None,
        },
        "recent_workouts": [
            {
                "date": w.scheduled_date.isoformat(),
                "type": w.workout_type,
                "completed": w.completed,
            }
            for w in recent_workouts
        ],
        "recent_fitness": [
            {
                "date": d.date.isoformat(),
                "sleep_hours": d.sleep_hours,
                "resting_hr": d.resting_heart_rate,
                "hrv": d.hrv,
            }
            for d in recent_fitness
        ],
    }

    coach = AICoach()
    response, interaction_id = coach.answer_question(
        question=request.message,
        context=context,
        db=db,
        user_id=request.user_id,
    )

    return ChatResponse(
        response=response,
        interaction_id=interaction_id,
    )


@app.post("/api/coach/analyze")
async def analyze_training(request: AnalyzeRequest, db: Session = Depends(get_db)):
    """Get AI analysis of recent training."""
    from ai_coach import AICoach

    user = db.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    start_date = date.today() - timedelta(days=request.days)

    fitness_data = db.query(FitnessData).filter(
        FitnessData.user_id == request.user_id,
        FitnessData.date >= start_date
    ).all()

    workouts = db.query(Workout).filter(
        Workout.user_id == request.user_id,
        Workout.scheduled_date >= start_date,
        Workout.scheduled_date <= date.today()
    ).all()

    active_plan = db.query(TrainingPlan).filter(
        TrainingPlan.user_id == request.user_id,
        TrainingPlan.status == "active"
    ).first()

    coach = AICoach()

    fitness_summary = [
        {
            "date": d.date.isoformat(),
            "activity_type": d.activity_type,
            "duration_minutes": d.duration_minutes,
            "distance_km": d.distance_km,
            "avg_heart_rate": d.avg_heart_rate,
            "perceived_effort": d.perceived_effort,
            "sleep_hours": d.sleep_hours,
            "resting_heart_rate": d.resting_heart_rate,
            "hrv": d.hrv,
            "stress_score": d.stress_score,
        }
        for d in fitness_data
    ]

    workout_summary = [
        {
            "date": w.scheduled_date.isoformat(),
            "type": w.workout_type,
            "planned_duration": w.duration_minutes,
            "intensity": w.intensity,
            "completed": w.completed,
            "actual_duration": w.actual_duration_minutes,
            "actual_effort": w.actual_perceived_effort,
        }
        for w in workouts
    ]

    plan_info = None
    if active_plan:
        plan_info = {
            "name": active_plan.plan_name,
            "start_date": active_plan.start_date.isoformat(),
            "end_date": active_plan.end_date.isoformat(),
        }

    analysis = coach.analyze_training(
        fitness_data=fitness_summary,
        workouts=workout_summary,
        plan=plan_info,
        db=db,
        user_id=request.user_id,
    )

    return {
        "analysis": analysis,
        "period_days": request.days,
        "workouts_analyzed": len(workouts),
        "fitness_entries": len(fitness_data),
    }


# ============== Health Check ==============

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AI Fitness Coach API",
        "version": "1.0.0",
        "docs": "/docs",
    }


# ============== Main Entry Point ==============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=True,
    )
