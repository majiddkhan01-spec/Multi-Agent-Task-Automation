from __future__ import annotations

from typing import Any

from database.db import session_scope
from database.repository import create_task, update_task
from llm_client import call_llm


def executor_agent(state: dict[str, Any]) -> dict[str, Any]:
    goal = state["goal"]
    index = state["current_index"]
    subtask = state["subtasks"][index]

    with session_scope() as db:
        task = create_task(db, goal=goal, subtask=subtask, status="pending")
        update_task(db, task.id, "running")
        task_id = task.id

    try:
        fallback = (
            f"Completed subtask: {subtask}\n\n"
            f"Practical output for the goal '{goal}': define the needed actions, note assumptions, "
            "and prepare this section for the final report."
        )
        result = call_llm(
            "You are an executor agent. Complete the assigned subtask with concise, useful detail.",
            f"Main goal:\n{goal}\n\nCurrent subtask:\n{subtask}",
            fallback,
        )
        with session_scope() as db:
            update_task(db, task_id, "completed", result=result)
        state["results"].append({"subtask": subtask, "result": result, "status": "completed", "task_id": task_id})
    except Exception as exc:
        error = str(exc)
        with session_scope() as db:
            update_task(db, task_id, "failed", error=error)
        state["results"].append({"subtask": subtask, "result": error, "status": "failed", "task_id": task_id})

    state["current_index"] = index + 1
    state["status"] = "executing"
    return state
