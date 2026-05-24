from __future__ import annotations

from sqlalchemy import desc
from sqlalchemy.orm import Session

from database.models import TaskAdvanced


def create_task(db: Session, goal: str, subtask: str, status: str = "pending") -> TaskAdvanced:
    task = TaskAdvanced(goal=goal, subtask=subtask, status=status)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task(
    db: Session,
    task_id: int,
    status: str,
    result: str | None = None,
    error: str | None = None,
) -> TaskAdvanced:
    task = db.get(TaskAdvanced, task_id)
    if task is None:
        raise ValueError(f"Task {task_id} was not found")
    task.status = status
    if result is not None:
        task.result = result
    if error is not None:
        task.error = error
    db.commit()
    db.refresh(task)
    return task


def list_tasks(db: Session, status: str | None = None, limit: int = 200) -> list[TaskAdvanced]:
    query = db.query(TaskAdvanced)
    if status and status.lower() != "all":
        query = query.filter(TaskAdvanced.status == status)
    return query.order_by(desc(TaskAdvanced.created_at)).limit(limit).all()
