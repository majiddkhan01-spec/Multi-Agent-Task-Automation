from agents.planner_agent import planner_agent
from agents.summary_agent import summary_agent
from workflows.agent_workflow import initial_state, should_continue


def test_planner_creates_subtasks_without_api_key():
    state = planner_agent(initial_state("Plan a small community event"))
    assert 3 <= len(state["subtasks"]) <= 6
    assert state["status"] == "planned"


def test_router_moves_to_summary_when_done():
    state = initial_state("Test")
    state["subtasks"] = ["one"]
    state["current_index"] = 1
    assert should_continue(state) == "summarize"


def test_summary_creates_report_without_api_key():
    state = initial_state("Write a blog post")
    state["results"] = [{"subtask": "Create outline", "result": "Outline complete", "status": "completed"}]
    state = summary_agent(state)
    assert "Final Summary" in state["final_summary"] or len(state["final_summary"]) > 20
    assert state["status"] == "completed"
