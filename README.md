# ExamTriage AI — Prerequisite-Aware Agentic Learning Companion

Last-mile engineering exam triage platform combining deterministic prerequisite-aware priority math, closed-loop micro-quiz mastery updates, RAG-grounded explanations over course notes & PYQs, and a live visible Agent Trace.

## Architecture
- **Backend (`backend/`):** Python, FastAPI, SQLite (`examtriage.db`), NumPy TF-IDF cosine RAG retriever, deterministic priority/mastery/planner/recommender engine, and an environment-configurable Ollama (`qwen3:4b`) client with graceful RAG synthesis fallback.
- **Frontend (`frontend/`):** React, Vite, Tailwind CSS 3-zone academic command center (Mastery & Priority Board, Coach Chat & Inline Quiz, Live Study Plan + Agent Trace).
- **Course-Agnostic Design:** All logic operates by `course_id` (`dbms` seeded under `backend/data/courses/dbms/`).

## Quick Start

### 1. Backend
```powershell
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload --port 8000
```
Optional Ollama configuration:
- `LLM_PROVIDER=ollama` (default)
- `OLLAMA_BASE_URL=http://localhost:11434`
- `OLLAMA_MODEL=qwen3:4b`

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Tests
```powershell
python -m pytest backend/tests -v
```
