# Multi-Agent Task Automation Platform

This project implements the platform described in `Vibe Coding Documentation .docx`: a FastAPI backend, LangGraph-style multi-agent workflow, Streamlit dashboard, Gemini/Groq LLM integration, and SQLAlchemy task tracking.

The app works in two modes:

- **Configured mode:** set `GEMINI_API_KEY` or `GROQ_API_KEY`, plus a Neon PostgreSQL `DATABASE_URL` in `.env`.
- **Local demo mode:** leave `.env` empty or use the default SQLite URL. The agents return deterministic fallback output so the full workflow can be tested immediately.

## Project Structure

```text
agents/              Planner, Executor, and Summary agents
api/                 FastAPI routes
database/            SQLAlchemy database setup, model, and repository
dashboard/           Streamlit user interface
workflows/           Agent state and LangGraph workflow
tests/               Basic agent tests
main.py              FastAPI entry point
setup_db.py          Creates database tables
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python setup_db.py
```

Edit `.env` when you are ready to use Gemini or Groq with Neon:

```text
DATABASE_URL=postgresql://USER:PASSWORD@HOST/neondb?sslmode=require
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-2.5-flash
GROQ_API_KEY=gsk_your_key_here
```

Use `LLM_PROVIDER=gemini`, `LLM_PROVIDER=groq`, or `LLM_PROVIDER=auto`. Auto tries Gemini first, then Groq.

## Run The Backend

```powershell
uvicorn main:app --reload
```

Open the API docs at:

```text
http://127.0.0.1:8000/docs
```

Available endpoints:

- `POST /run-task`
- `GET /run-task-stream?goal=...`
- `GET /tasks`
- `GET /health`

## Run The Dashboard

Open a second terminal:

```powershell
streamlit run dashboard/app.py
```

The dashboard lets you submit a goal, watch live agent progress, view the final report, and inspect stored task records.

## Test

```powershell
pytest
```
