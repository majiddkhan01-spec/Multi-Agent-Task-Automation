from __future__ import annotations

import re
from typing import Any

from llm_client import call_llm, numbered_fallback


def _parse_subtasks(text: str) -> list[str]:
    subtasks: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        line = re.sub(r"^\s*(?:[-*]|\d+[\).\:-])\s*", "", line).strip()
        if line:
            subtasks.append(line)
    return subtasks[:6]


def planner_agent(state: dict[str, Any]) -> dict[str, Any]:
    goal = state["goal"]
    fallback = numbered_fallback(
        goal,
        [
            "Clarify the objective and success criteria",
            "Research the key facts, constraints, and assumptions",
            "Create a practical execution plan",
            "Identify risks, dependencies, and validation checks",
            "Prepare the final deliverable structure",
        ],
    )
    response = call_llm(
        "You are a planner agent. Return only a clean numbered list of 3 to 6 actionable subtasks.",
        f"Break this goal into subtasks:\n\n{goal}",
        fallback,
    )
    subtasks = _parse_subtasks(response) or _parse_subtasks(fallback)
    state.update({"subtasks": subtasks, "current_index": 0, "results": [], "status": "planned"})
    return state
