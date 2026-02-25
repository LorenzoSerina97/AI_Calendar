"""
Database models and setup for Motion Similar.
Uses SQLAlchemy ORM with SQLite.
"""

import os
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

# Database path - same directory as the script
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "motion_similar.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# --- Models ---


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    status = Column(String(20), default="active")  # active, archived
    created_at = Column(DateTime, default=datetime.utcnow)

    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, default="")
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    priority = Column(Integer, default=3)  # 1 (low) - 5 (critical)
    status = Column(String(20), default="todo")  # todo, in_progress, done
    estimated_minutes = Column(Integer, default=60)
    due_date = Column(Date, nullable=True)
    recurrence = Column(String(20), default="none")  # none, daily, weekly
    labels = Column(String(500), default="")  # comma-separated labels
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="tasks")
    calendar_blocks = relationship(
        "CalendarBlock", back_populates="task", cascade="all, delete-orphan"
    )


class CalendarBlock(Base):
    __tablename__ = "calendar_blocks"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=True)
    title = Column(String(300), default="")  # for manual blocks without a task
    date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    is_manual = Column(Boolean, default=False)

    task = relationship("Task", back_populates="calendar_blocks")


# --- DB Helpers ---


def init_db():
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Dependency for FastAPI - yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
