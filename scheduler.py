"""
Deterministic auto-scheduler for Motion Similar.
Assigns tasks to calendar time blocks based on priority, urgency, and availability.
"""

from datetime import date, time, timedelta, datetime
from typing import List, Tuple

from sqlalchemy.orm import Session

from database import Task, CalendarBlock


def _time_to_minutes(t: time) -> int:
    """Convert a time object to minutes since midnight."""
    return t.hour * 60 + t.minute


def _minutes_to_time(minutes: int) -> time:
    """Convert minutes since midnight to a time object."""
    return time(minutes // 60, minutes % 60)


def _calculate_priority_score(task: Task, reference_date: date) -> float:
    """
    Calculate a scheduling priority score for a task.
    Higher score = scheduled first.

    Score = base_priority * 10 + urgency_bonus
    urgency_bonus: more urgent (closer to due_date) = higher score
    """
    base = task.priority * 10

    if task.due_date:
        days_until_due = (task.due_date - reference_date).days
        if days_until_due <= 0:
            urgency = 50  # overdue — highest urgency
        elif days_until_due <= 1:
            urgency = 40
        elif days_until_due <= 3:
            urgency = 30
        elif days_until_due <= 7:
            urgency = 20
        else:
            urgency = max(0, 15 - days_until_due)
    else:
        urgency = 0

    return base + urgency


def _get_occupied_slots(
    db: Session, target_date: date
) -> List[Tuple[int, int]]:
    """
    Get all occupied time slots for a given date as (start_minutes, end_minutes).
    Only considers manual blocks (auto-scheduled blocks will be deleted and recreated).
    """
    blocks = (
        db.query(CalendarBlock)
        .filter(CalendarBlock.date == target_date, CalendarBlock.is_manual == True)
        .all()
    )
    return [
        (_time_to_minutes(b.start_time), _time_to_minutes(b.end_time))
        for b in blocks
    ]


def _find_free_slots(
    occupied: List[Tuple[int, int]],
    work_start: int,
    work_end: int,
) -> List[Tuple[int, int]]:
    """
    Find free time slots within work hours, given occupied slots.
    Returns list of (start_minutes, end_minutes) for available gaps.
    """
    # Sort occupied by start time
    occupied_sorted = sorted(occupied, key=lambda x: x[0])

    free = []
    current = work_start

    for occ_start, occ_end in occupied_sorted:
        # Clamp to work hours
        occ_start = max(occ_start, work_start)
        occ_end = min(occ_end, work_end)

        if occ_start > current:
            free.append((current, occ_start))
        current = max(current, occ_end)

    if current < work_end:
        free.append((current, work_end))

    return free


def generate_schedule(
    db: Session,
    week_start: date,
    work_start: time = time(9, 0),
    work_end: time = time(18, 0),
    max_block_minutes: int = 120,
    work_days: List[int] = None,
) -> dict:
    """
    Generate an auto-scheduled calendar for the given week.

    1. Remove all previously auto-scheduled blocks for the week
    2. Get all schedulable tasks (todo/in_progress with estimated_minutes > 0)
    3. Sort by priority score
    4. Greedily fill available slots across work days

    Returns dict with blocks_created, tasks_scheduled, message.
    """
    if work_days is None:
        work_days = [0, 1, 2, 3, 4]  # Mon-Fri

    ws_minutes = _time_to_minutes(work_start)
    we_minutes = _time_to_minutes(work_end)

    # Calculate the days of the week
    days = []
    for i in range(7):
        d = week_start + timedelta(days=i)
        if d.weekday() in work_days:
            days.append(d)

    # Remove existing auto-scheduled blocks for the week
    week_end = week_start + timedelta(days=6)
    db.query(CalendarBlock).filter(
        CalendarBlock.date >= week_start,
        CalendarBlock.date <= week_end,
        CalendarBlock.is_manual == False,
    ).delete()
    db.flush()

    # Get schedulable tasks
    tasks = (
        db.query(Task)
        .filter(
            Task.status.in_(["todo", "in_progress"]),
            Task.estimated_minutes > 0,
        )
        .all()
    )

    if not tasks:
        db.commit()
        return {
            "blocks_created": 0,
            "tasks_scheduled": 0,
            "message": "Nessun task da schedulare.",
        }

    # Calculate remaining minutes for each task (subtract already scheduled minutes)
    task_remaining = {}
    for task in tasks:
        already_scheduled = sum(
            _time_to_minutes(b.end_time) - _time_to_minutes(b.start_time)
            for b in task.calendar_blocks
            if b.is_manual
        )
        remaining = task.estimated_minutes - already_scheduled
        if remaining > 0:
            task_remaining[task.id] = remaining

    # Sort tasks by priority score
    scored_tasks = [
        (task, _calculate_priority_score(task, week_start))
        for task in tasks
        if task.id in task_remaining
    ]
    scored_tasks.sort(key=lambda x: x[1], reverse=True)

    blocks_created = 0
    tasks_scheduled = set()

    for day in days:
        occupied = _get_occupied_slots(db, day)
        free_slots = _find_free_slots(occupied, ws_minutes, we_minutes)

        slot_idx = 0

        for task, score in scored_tasks:
            if task.id not in task_remaining or task_remaining[task.id] <= 0:
                continue

            while slot_idx < len(free_slots) and task_remaining[task.id] > 0:
                slot_start, slot_end = free_slots[slot_idx]
                available = slot_end - slot_start

                if available <= 0:
                    slot_idx += 1
                    continue

                # Determine block size
                needed = task_remaining[task.id]
                block_size = min(needed, available, max_block_minutes)

                if block_size < 15:
                    # Skip slots too small
                    slot_idx += 1
                    continue

                # Create the block
                block = CalendarBlock(
                    task_id=task.id,
                    title=task.title,
                    date=day,
                    start_time=_minutes_to_time(slot_start),
                    end_time=_minutes_to_time(slot_start + block_size),
                    is_manual=False,
                )
                db.add(block)
                blocks_created += 1
                tasks_scheduled.add(task.id)
                task_remaining[task.id] -= block_size

                # Update the free slot
                new_start = slot_start + block_size
                if new_start < slot_end:
                    free_slots[slot_idx] = (new_start, slot_end)
                else:
                    slot_idx += 1

                if task_remaining[task.id] <= 0:
                    break

    db.commit()

    return {
        "blocks_created": blocks_created,
        "tasks_scheduled": len(tasks_scheduled),
        "message": f"Schedulati {len(tasks_scheduled)} task in {blocks_created} blocchi.",
    }
