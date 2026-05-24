from __future__ import annotations

from typing import Any, TypedDict

from agents.executor_agent import executor_agent
from agents.planner_agent import planner_agent
from agents.summary_agent import summary_agent


class AgentState(TypedDict):
    goal: str
    subtasks: list[str]
    current_index: int
    results: list[dict[str, Any]]
    status: str
    final_summary: str


def initial_state(goal: str) -> AgentState:
    return {
        "goal": goal,
        "subtasks": [],
        "current_index": 0,
        "results": [],
        "status": "starting",
        "final_summary": "",
    }


def should_continue(state: AgentState) -> str:
    if state["current_index"] < len(state["subtasks"]):
        return "execute"
    return "summarize"


def build_workflow():
    from langgraph.graph import END, StateGraph

    graph = StateGraph(AgentState)
    graph.add_node("planner", planner_agent)
    graph.add_node("executor", executor_agent)
    graph.add_node("summary", summary_agent)

    graph.set_entry_point("planner")
    graph.add_conditional_edges("planner", should_continue, {"execute": "executor", "summarize": "summary"})
    graph.add_conditional_edges("executor", should_continue, {"execute": "executor", "summarize": "summary"})
    graph.add_edge("summary", END)
    return graph.compile()


def run_workflow(goal: str) -> AgentState:
    workflow = build_workflow()
    return workflow.invoke(initial_state(goal))


def run_workflow_steps(goal: str):
    state = initial_state(goal)
    yield {"type": "status", "message": "Planner Agent is breaking down your goal...", "agent": "planner"}
    state = planner_agent(state)
    yield {
        "type": "planned",
        "message": f"Planner Agent created {len(state['subtasks'])} subtasks.",
        "agent": "planner",
        "subtasks": state["subtasks"],
        "total": len(state["subtasks"]),
    }

    while state["current_index"] < len(state["subtasks"]):
        subtask = state["subtasks"][state["current_index"]]
        yield {
            "type": "executing",
            "message": f"Running subtask {state['current_index'] + 1}/{len(state['subtasks'])}: {subtask}",
            "agent": "executor",
            "index": state["current_index"] + 1,
            "total": len(state["subtasks"]),
            "subtask": subtask,
        }
        state = executor_agent(state)
        latest = state["results"][-1]
        yield {
            "type": "completed",
            "message": f"Completed subtask {state['current_index']}/{len(state['subtasks'])}.",
            "agent": "executor",
            "index": state["current_index"],
            "total": len(state["subtasks"]),
            "subtask": latest["subtask"],
            "status": latest["status"],
            "result": latest["result"],
        }

    yield {"type": "status", "message": "Summary Agent is preparing the final report...", "agent": "summary"}
    state = summary_agent(state)
    yield {
        "type": "done",
        "message": "All agents completed the workflow.",
        "agent": "summary",
        "summary": state["final_summary"],
        "state": state,
    }
