"""
Motion Similar — Local Productivity System
FastAPI server serving both REST API and static frontend.
"""

import logging
from contextlib import asynccontextmanager
from datetime import date, time, timedelta
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import CalendarBlock, Project, Task, get_db, init_db
from schemas import (
    AIDecomposeResponse,
    CalendarBlockCreate,
    CalendarBlockOut,
    CalendarBlockUpdate,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    ScheduleRequest,
    ScheduleResponse,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from scheduler import generate_schedule

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    init_db()
    logger.info("Database initialized.")
    yield


app = FastAPI(title="Motion Similar", version="1.0.0", lifespan=lifespan)


# --- Project Endpoints ---


@app.get("/api/projects", response_model=list[ProjectOut])
def list_projects(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Project)
    if status:
        query = query.filter(Project.status == status)
    projects = query.order_by(Project.created_at.desc()).all()

    result = []
    for p in projects:
        task_count = db.query(Task).filter(Task.project_id == p.id).count()
        result.append(
            ProjectOut(
                id=p.id,
                name=p.name,
                description=p.description,
                status=p.status,
                created_at=p.created_at,
                task_count=task_count,
            )
        )
    return result


@app.post("/api/projects", response_model=ProjectOut)
def create_project(data: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(name=data.name, description=data.description)
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        status=project.status,
        created_at=project.created_at,
        task_count=0,
    )


@app.put("/api/projects/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int, data: ProjectUpdate, db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Progetto non trovato.")

    if data.name is not None:
        project.name = data.name
    if data.description is not None:
        project.description = data.description
    if data.status is not None:
        project.status = data.status

    db.commit()
    db.refresh(project)
    task_count = db.query(Task).filter(Task.project_id == project.id).count()
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        status=project.status,
        created_at=project.created_at,
        task_count=task_count,
    )


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Progetto non trovato.")
    db.delete(project)
    db.commit()
    return {"message": "Progetto eliminato."}


# --- Task Endpoints ---


@app.get("/api/tasks", response_model=list[TaskOut])
def list_tasks(
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    priority: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Task)
    if project_id is not None:
        query = query.filter(Task.project_id == project_id)
    if status:
        query = query.filter(Task.status == status)
    if priority is not None:
        query = query.filter(Task.priority == priority)
    return query.order_by(Task.priority.desc(), Task.created_at.desc()).all()


@app.post("/api/tasks", response_model=TaskOut)
def create_task(data: TaskCreate, db: Session = Depends(get_db)):
    if data.project_id:
        project = db.query(Project).filter(Project.id == data.project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Progetto non trovato.")

    task = Task(
        title=data.title,
        description=data.description,
        project_id=data.project_id,
        priority=data.priority,
        estimated_minutes=data.estimated_minutes,
        due_date=data.due_date,
        recurrence=data.recurrence,
        labels=data.labels,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.put("/api/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, data: TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task non trovato.")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    return task


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task non trovato.")
    db.delete(task)
    db.commit()
    return {"message": "Task eliminato."}


# --- Calendar Endpoints ---


@app.get("/api/calendar", response_model=list[CalendarBlockOut])
def get_calendar(
    week: date = Query(..., description="Lunedì della settimana (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    week_end = week + timedelta(days=6)
    blocks = (
        db.query(CalendarBlock)
        .filter(CalendarBlock.date >= week, CalendarBlock.date <= week_end)
        .order_by(CalendarBlock.date, CalendarBlock.start_time)
        .all()
    )

    result = []
    for b in blocks:
        task_title = None
        if b.task_id and b.task:
            task_title = b.task.title
        result.append(
            CalendarBlockOut(
                id=b.id,
                task_id=b.task_id,
                title=b.title or task_title or "",
                date=b.date,
                start_time=b.start_time,
                end_time=b.end_time,
                is_manual=b.is_manual,
                task_title=task_title,
            )
        )
    return result


@app.post("/api/calendar/block", response_model=CalendarBlockOut)
def create_block(data: CalendarBlockCreate, db: Session = Depends(get_db)):
    if data.task_id:
        task = db.query(Task).filter(Task.id == data.task_id).first()
        if not task:
            raise HTTPException(status_code=404, detail="Task non trovato.")

    block = CalendarBlock(
        task_id=data.task_id,
        title=data.title,
        date=data.date,
        start_time=data.start_time,
        end_time=data.end_time,
        is_manual=data.is_manual,
    )
    db.add(block)
    db.commit()
    db.refresh(block)

    task_title = None
    if block.task_id and block.task:
        task_title = block.task.title

    return CalendarBlockOut(
        id=block.id,
        task_id=block.task_id,
        title=block.title or task_title or "",
        date=block.date,
        start_time=block.start_time,
        end_time=block.end_time,
        is_manual=block.is_manual,
        task_title=task_title,
    )


@app.put("/api/calendar/block/{block_id}", response_model=CalendarBlockOut)
def update_block(
    block_id: int, data: CalendarBlockUpdate, db: Session = Depends(get_db)
):
    block = db.query(CalendarBlock).filter(CalendarBlock.id == block_id).first()
    if not block:
        raise HTTPException(status_code=404, detail="Blocco non trovato.")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(block, field, value)

    db.commit()
    db.refresh(block)

    task_title = None
    if block.task_id and block.task:
        task_title = block.task.title

    return CalendarBlockOut(
        id=block.id,
        task_id=block.task_id,
        title=block.title or task_title or "",
        date=block.date,
        start_time=block.start_time,
        end_time=block.end_time,
        is_manual=block.is_manual,
        task_title=task_title,
    )


@app.delete("/api/calendar/block/{block_id}")
def delete_block(block_id: int, db: Session = Depends(get_db)):
    block = db.query(CalendarBlock).filter(CalendarBlock.id == block_id).first()
    if not block:
        raise HTTPException(status_code=404, detail="Blocco non trovato.")
    db.delete(block)
    db.commit()
    return {"message": "Blocco eliminato."}


# --- Schedule Endpoint ---


@app.post("/api/schedule/generate", response_model=ScheduleResponse)
def schedule_generate(
    week: date = Query(..., description="Lunedì della settimana (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    result = generate_schedule(db, week_start=week)
    return ScheduleResponse(**result)


# --- AI Endpoint ---


@app.post("/api/ai/decompose-project/{project_id}", response_model=AIDecomposeResponse)
def ai_decompose_project(
    project_id: int,
    model: Optional[str] = Query(None, description="Modello Ollama da usare"),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Progetto non trovato.")

    try:
        from ai_assistant import decompose_project

        tasks = decompose_project(db, project, model=model)
        task_outs = [
            TaskOut.model_validate(t, from_attributes=True) for t in tasks
        ]
        return AIDecomposeResponse(
            tasks_created=len(tasks),
            tasks=task_outs,
            message=f"Creati {len(tasks)} task dal progetto '{project.name}'.",
        )
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# --- Static Files & Frontend ---

import os

static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(static_dir, "index.html"))


# Mount static files AFTER the root route
app.mount("/static", StaticFiles(directory=static_dir), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
