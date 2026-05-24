from __future__ import annotations

from typing import Any

from llm_client import call_llm


def summary_agent(state: dict[str, Any]) -> dict[str, Any]:
    goal = state["goal"]
    result_text = "\n\n".join(
        f"Subtask: {item['subtask']}\nStatus: {item['status']}\nOutput: {item['result']}"
        for item in state["results"]
    )
    fallback = (
        f"## Final Summary\n\nGoal: {goal}\n\n"
        "### Completed Work\n"
        + "\n".join(f"- {item['subtask']} ({item['status']})" for item in state["results"])
        + "\n\n### Recommendation\nUse the completed subtask outputs as the execution roadmap and review any failed items before delivery."
    )
    final_summary = call_llm(
        "You are a summary agent. Produce a professional markdown report with sections, insights, and next steps.",
        f"Create the final report for this goal:\n{goal}\n\nAgent outputs:\n{result_text}",
        fallback,
    )
    state.update({"final_summary": final_summary, "status": "completed"})
    return state
