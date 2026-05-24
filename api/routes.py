from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database.db import get_db
from database.repository import list_tasks
from llm_client import provider_status
from workflows.agent_workflow import run_workflow, run_workflow_steps

router = APIRouter()


class RunTaskRequest(BaseModel):
    goal: str = Field(..., min_length=3, examples=["Create a project plan for launching a small bakery"])


def task_to_dict(task) -> dict:
    return {
        "id": task.id,
        "goal": task.goal,
        "subtask": task.subtask,
        "status": task.status,
        "result": task.result,
        "error": task.error,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "llm": provider_status()}


@router.post("/run-task")
def run_task(payload: RunTaskRequest) -> dict:
    try:
        state = run_workflow(payload.goal)
        return {"goal": payload.goal, "subtasks": state["subtasks"], "results": state["results"], "summary": state["final_summary"]}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/run-task-stream")
def run_task_stream(goal: str = Query(..., min_length=3)):
    def event_stream():
        try:
            for event in run_workflow_steps(goal):
                yield f"data: {json.dumps(event, default=str)}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/tasks")
def get_tasks(
    status: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[dict]:
    return [task_to_dict(task) for task in list_tasks(db, status=status, limit=limit)]
