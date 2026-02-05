"""
Database models and setup for AI Fitness Coach.
Uses SQLAlchemy with SQLite backend.
"""

from datetime import datetime, date
from typing import Optional
import json

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

from config import config

# Create database engine
engine = create_engine(
    config.DATABASE_URL,
    connect_args={"check_same_thread": False}  # Needed for SQLite
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db():
    """Dependency for getting database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class User(Base):
    """User model for storing user information."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    age = Column(Integer)
    sex = Column(String(20))
    weight_kg = Column(Float)
    height_cm = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    garmin_email = Column(String(255))
    garmin_password_encrypted = Column(Text)  # Store encrypted
    calendar_url = Column(String(500))
    calendar_username = Column(String(255))
    calendar_password_encrypted = Column(Text)  # Store encrypted

    # Relationships
    goals = relationship("UserGoal", back_populates="user")
    fitness_data = relationship("FitnessData", back_populates="user")
    training_plans = relationship("TrainingPlan", back_populates="user")
    workouts = relationship("Workout", back_populates="user")
    ai_interactions = relationship("AIInteraction", back_populates="user")


class UserGoal(Base):
    """User goals for training."""

    __tablename__ = "user_goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    goal_type = Column(String(50))  # 'performance', 'weight_loss', 'general_fitness', 'race_prep'
    target_description = Column(Text)
    target_date = Column(Date)
    current_fitness_level = Column(String(20))  # 'beginner', 'intermediate', 'advanced'
    available_hours_per_week = Column(Float)
    preferred_activities = Column(Text)  # JSON array
    available_equipment = Column(Text)  # JSON array
    injuries_limitations = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="goals")
    training_plans = relationship("TrainingPlan", back_populates="goal")

    @property
    def preferred_activities_list(self) -> list:
        """Get preferred activities as a list."""
        if self.preferred_activities:
            return json.loads(self.preferred_activities)
        return []

    @preferred_activities_list.setter
    def preferred_activities_list(self, value: list):
        """Set preferred activities from a list."""
        self.preferred_activities = json.dumps(value)

    @property
    def available_equipment_list(self) -> list:
        """Get available equipment as a list."""
        if self.available_equipment:
            return json.loads(self.available_equipment)
        return []

    @available_equipment_list.setter
    def available_equipment_list(self, value: list):
        """Set available equipment from a list."""
        self.available_equipment = json.dumps(value)


class FitnessData(Base):
    """Fitness and health data from Garmin or manual entry."""

    __tablename__ = "fitness_data"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False)
    activity_type = Column(String(50))
    duration_minutes = Column(Integer)
    distance_km = Column(Float)
    avg_heart_rate = Column(Integer)
    max_heart_rate = Column(Integer)
    calories = Column(Integer)
    elevation_gain_m = Column(Float)
    perceived_effort = Column(Integer)  # 1-10 scale
    sleep_hours = Column(Float)
    resting_heart_rate = Column(Integer)
    hrv = Column(Float)  # Heart Rate Variability
    stress_score = Column(Integer)
    steps = Column(Integer)
    active_minutes = Column(Integer)
    synced_from = Column(String(20))  # 'garmin', 'manual'
    raw_data = Column(Text)  # JSON for full Garmin data
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="fitness_data")

    @property
    def raw_data_dict(self) -> dict:
        """Get raw data as a dictionary."""
        if self.raw_data:
            return json.loads(self.raw_data)
        return {}

    @raw_data_dict.setter
    def raw_data_dict(self, value: dict):
        """Set raw data from a dictionary."""
        self.raw_data = json.dumps(value)


class TrainingPlan(Base):
    """AI-generated training plans."""

    __tablename__ = "training_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_name = Column(String(200))
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    goal_id = Column(Integer, ForeignKey("user_goals.id"))
    ai_rationale = Column(Text)  # Why this plan was created
    status = Column(String(20), default="active")  # 'active', 'completed', 'abandoned'
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="training_plans")
    goal = relationship("UserGoal", back_populates="training_plans")
    workouts = relationship("Workout", back_populates="plan")


class Workout(Base):
    """Individual workouts within a training plan."""

    __tablename__ = "workouts"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("training_plans.id"))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    scheduled_date = Column(Date, nullable=False)
    workout_type = Column(String(50))  # 'run', 'bike', 'strength', 'rest', 'cross_training'
    workout_description = Column(String(500))
    duration_minutes = Column(Integer)
    intensity = Column(String(20))  # 'easy', 'moderate', 'hard', 'recovery'
    specific_instructions = Column(Text)  # Detailed workout (intervals, etc.)
    target_heart_rate_zone = Column(String(20))  # 'zone1', 'zone2', etc.
    completed = Column(Boolean, default=False)
    actual_duration_minutes = Column(Integer)
    actual_perceived_effort = Column(Integer)
    notes = Column(Text)
    synced_to_calendar = Column(Boolean, default=False)
    calendar_event_id = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    plan = relationship("TrainingPlan", back_populates="workouts")
    user = relationship("User", back_populates="workouts")


class AIInteraction(Base):
    """Log of AI interactions for history and debugging."""

    __tablename__ = "ai_interactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    interaction_type = Column(String(50))  # 'plan_generation', 'plan_adjustment', 'question', 'analysis'
    prompt = Column(Text)
    response = Column(Text)
    context_data = Column(Text)  # JSON of relevant data used
    tokens_used = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="ai_interactions")

    @property
    def context_data_dict(self) -> dict:
        """Get context data as a dictionary."""
        if self.context_data:
            return json.loads(self.context_data)
        return {}

    @context_data_dict.setter
    def context_data_dict(self, value: dict):
        """Set context data from a dictionary."""
        self.context_data = json.dumps(value)


def init_db():
    """Initialize the database, creating all tables."""
    Base.metadata.create_all(bind=engine)


def drop_db():
    """Drop all tables (use with caution)."""
    Base.metadata.drop_all(bind=engine)


if __name__ == "__main__":
    # Initialize database when run directly
    print("Initializing database...")
    init_db()
    print("Database initialized successfully!")
