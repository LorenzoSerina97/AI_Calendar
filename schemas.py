"""
Pydantic schemas for request/response validation.
"""

from datetime import date, time, datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# --- Project Schemas ---


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None  # active, archived


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str
    status: str
    created_at: datetime
    task_count: int = 0

    class Config:
        from_attributes = True


# --- Task Schemas ---


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: str = ""
    project_id: Optional[int] = None
    priority: int = Field(3, ge=1, le=5)
    estimated_minutes: int = Field(60, ge=5)
    due_date: Optional[date] = None
    recurrence: str = "none"
    labels: str = ""


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    project_id: Optional[int] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    status: Optional[str] = None  # todo, in_progress, done
    estimated_minutes: Optional[int] = Field(None, ge=5)
    due_date: Optional[date] = None
    recurrence: Optional[str] = None
    labels: Optional[str] = None


class TaskOut(BaseModel):
    id: int
    title: str
    description: str
    project_id: Optional[int]
    priority: int
    status: str
    estimated_minutes: int
    due_date: Optional[date]
    recurrence: str
    labels: str
    created_at: datetime

    class Config:
        from_attributes = True


# --- Calendar Block Schemas ---


class CalendarBlockCreate(BaseModel):
    task_id: Optional[int] = None
    title: str = ""
    date: date
    start_time: time
    end_time: time
    is_manual: bool = True


class CalendarBlockUpdate(BaseModel):
    task_id: Optional[int] = None
    title: Optional[str] = None
    date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None


class CalendarBlockOut(BaseModel):
    id: int
    task_id: Optional[int]
    title: str
    date: date
    start_time: time
    end_time: time
    is_manual: bool
    task_title: Optional[str] = None  # populated from join

    class Config:
        from_attributes = True


# --- Schedule Schemas ---


class ScheduleRequest(BaseModel):
    week_start: date  # Monday of the week to schedule
    work_start: time = time(9, 0)
    work_end: time = time(18, 0)
    max_block_minutes: int = 120
    work_days: List[int] = [0, 1, 2, 3, 4]  # 0=Monday ... 4=Friday


class ScheduleResponse(BaseModel):
    blocks_created: int
    tasks_scheduled: int
    message: str


# --- AI Schemas ---


class AIDecomposeResponse(BaseModel):
    tasks_created: int
    tasks: List[TaskOut]
    message: str
