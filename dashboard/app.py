from __future__ import annotations

import json
import os
from urllib.parse import urlencode

import pandas as pd
import requests
import streamlit as st


API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


st.set_page_config(page_title="Multi-Agent Task Automation", page_icon="AI", layout="wide")

st.markdown(
    """
    <style>
    .agent-card {
        border: 1px solid #d6dbe6;
        border-radius: 8px;
        padding: 1rem;
        min-height: 118px;
        background: #ffffff;
    }
    .agent-waiting { border-left: 6px solid #2f80ed; }
    .agent-running { border-left: 6px solid #f2b84b; }
    .agent-completed { border-left: 6px solid #2e9f68; }
    .small-muted { color: #5f6b7a; font-size: 0.92rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_agent_card(title: str, status: str, message: str) -> None:
    css_status = {"waiting": "agent-waiting", "running": "agent-running", "completed": "agent-completed"}.get(status, "agent-waiting")
    st.markdown(
        f"""
        <div class="agent-card {css_status}">
            <h4>{title}</h4>
            <strong>{status.title()}</strong>
            <p class="small-muted">{message}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def read_sse_lines(response):
    for raw_line in response.iter_lines(decode_unicode=True):
        if not raw_line or not raw_line.startswith("data: "):
            continue
        yield json.loads(raw_line.replace("data: ", "", 1))


def fetch_tasks(status: str = "All") -> list[dict]:
    params = {} if status == "All" else {"status": status.lower()}
    try:
        response = requests.get(f"{API_BASE_URL}/tasks", params=params, timeout=20)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.warning(f"Could not load task dashboard data: {exc}")
        return []


def fetch_health() -> dict:
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return {"status": "offline", "llm": {"active_provider": "unknown", "model": "unknown"}}


health = fetch_health()
llm_status = health.get("llm", {})

st.title("Multi-Agent Task Automation Platform")
st.caption("Planner, Executor, and Summary agents orchestrated with FastAPI, LangGraph, Gemini/Groq, and database tracking.")

with st.sidebar:
    st.header("Connection")
    st.write(API_BASE_URL)
    st.caption("Start the FastAPI backend before running agents.")
    st.header("Model")
    st.write(f"Provider: {llm_status.get('active_provider', 'unknown')}")
    st.write(f"Model: {llm_status.get('model', 'unknown')}")

goal = st.text_area(
    "Enter your goal",
    placeholder="Example: Create a launch plan for an online course about Python automation",
    height=120,
)

run_clicked = st.button("Run Agents", type="primary", width="stretch")

if run_clicked:
    if not goal.strip():
        st.error("Please enter a goal first.")
    else:
        planner_col, executor_col, summary_col = st.columns(3)
        progress = st.progress(0)
        status_box = st.empty()
        subtasks_box = st.empty()
        log_box = st.empty()
        summary_box = st.empty()

        agent_state = {
            "planner": ("running", "Breaking down the goal..."),
            "executor": ("waiting", "Waiting for the plan."),
            "summary": ("waiting", "Waiting for execution results."),
        }

        with planner_col:
            planner_slot = st.empty()
        with executor_col:
            executor_slot = st.empty()
        with summary_col:
            summary_slot = st.empty()

        def refresh_cards() -> None:
            with planner_slot:
                render_agent_card("Planner Agent", *agent_state["planner"])
            with executor_slot:
                render_agent_card("Executor Agent", *agent_state["executor"])
            with summary_slot:
                render_agent_card("Summary Agent", *agent_state["summary"])

        refresh_cards()
        status_box.info("Planner Agent is breaking down your goal...")

        stream_url = f"{API_BASE_URL}/run-task-stream?{urlencode({'goal': goal.strip()})}"
        try:
            with requests.get(stream_url, stream=True, timeout=300) as response:
                response.raise_for_status()
                logs: list[str] = []
                for event in read_sse_lines(response):
                    event_type = event.get("type")
                    message = event.get("message", "")
                    logs.append(message)

                    if event_type == "planned":
                        agent_state["planner"] = ("completed", "Subtasks generated.")
                        agent_state["executor"] = ("running", "Starting subtask execution.")
                        subtasks = event.get("subtasks", [])
                        subtasks_box.markdown("### Planned Subtasks\n" + "\n".join(f"{i}. {task}" for i, task in enumerate(subtasks, start=1)))
                        progress.progress(5)
                    elif event_type == "executing":
                        total = max(event.get("total", 1), 1)
                        index = event.get("index", 1)
                        agent_state["executor"] = ("running", f"{index}/{total}: {event.get('subtask', '')}")
                        progress.progress(min(int(((index - 1) / total) * 85) + 5, 90))
                        status_box.warning(message)
                    elif event_type == "completed":
                        total = max(event.get("total", 1), 1)
                        index = event.get("index", total)
                        progress.progress(min(int((index / total) * 85) + 5, 95))
                        status_box.success(message)
                    elif event_type == "done":
                        agent_state["executor"] = ("completed", "All subtasks completed.")
                        agent_state["summary"] = ("completed", "Final report ready.")
                        progress.progress(100)
                        status_box.success("Workflow completed.")
                        summary_box.markdown("## Final Summary Report\n" + event.get("summary", ""))
                    elif event_type == "error":
                        status_box.error(message)
                        agent_state["executor"] = ("waiting", "Stopped because an error occurred.")
                    elif event.get("agent") == "summary":
                        agent_state["summary"] = ("running", "Preparing the final report.")

                    refresh_cards()
                    log_box.markdown("### Live Agent Log\n" + "\n".join(f"- {item}" for item in logs))
        except requests.RequestException as exc:
            st.error(f"Could not connect to the backend: {exc}")

st.divider()
st.header("Task Execution Dashboard")

dash_col, filter_col = st.columns([1, 2])
with dash_col:
    refresh = st.button("Refresh Dashboard", width="stretch")
with filter_col:
    selected_status = st.selectbox("Status Filter", ["All", "completed", "running", "pending", "failed"])

tasks = fetch_tasks(selected_status)
df = pd.DataFrame(tasks)

total = len(df)
completed = int((df["status"] == "completed").sum()) if not df.empty and "status" in df else 0
running = int((df["status"] == "running").sum()) if not df.empty and "status" in df else 0
failed = int((df["status"] == "failed").sum()) if not df.empty and "status" in df else 0

metric_cols = st.columns(4)
metric_cols[0].metric("Total Tasks", total)
metric_cols[1].metric("Completed", completed)
metric_cols[2].metric("Running", running)
metric_cols[3].metric("Failed", failed)

if df.empty:
    st.info("No task records yet. Run the agents to populate the dashboard.")
else:
    display_columns = [col for col in ["id", "goal", "subtask", "status", "result", "error", "created_at"] if col in df.columns]
    st.dataframe(df[display_columns], width="stretch", hide_index=True)
