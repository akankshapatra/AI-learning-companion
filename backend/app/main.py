"""FastAPI application and API endpoints for ExamTriage AI."""

from __future__ import annotations

import uuid
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .agents.orchestrator import ExamTriageOrchestrator
from .db import StateStore
from .llm.client import LLMClient
from .models import (
    ChatRequest,
    ChatResponse,
    QuizGenerateRequest,
    QuizPayload,
    QuizSubmitRequest,
    QuizSubmitResponse,
    ResetDemoRequest,
    StateResponse,
    UpdateSettingsRequest,
)
from .rag.retriever import CourseRAGRegistry


def create_app(
    store: StateStore | None = None,
    rag_registry: CourseRAGRegistry | None = None,
    llm_client: LLMClient | None = None,
) -> FastAPI:
    app = FastAPI(
        title="ExamTriage AI",
        description="Prerequisite-Aware Agentic Learning Companion",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    state_store = store or StateStore()
    rag = rag_registry or CourseRAGRegistry()
    llm = llm_client or LLMClient()
    orchestrator = ExamTriageOrchestrator(
        store=state_store,
        rag_registry=rag,
        llm_client=llm,
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "model": llm.model, "provider": llm.provider}

    @app.get("/api/state", response_model=StateResponse)
    def get_state(course_id: str = Query(default="dbms")) -> dict:
        try:
            return state_store.get_state(course_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/settings", response_model=StateResponse)
    def update_settings(payload: UpdateSettingsRequest) -> dict:
        try:
            state = state_store.update_settings(
                course_id=payload.course_id,
                days_until_exam=payload.days_until_exam,
                daily_hours=payload.daily_hours,
            )
            trace = [
                {
                    "step": 1,
                    "agent": "Orchestrator",
                    "action": "update_exam_constraints",
                    "status": "completed",
                    "summary": (
                        f"Updated exam settings: {state['settings']['days_until_exam']} days, "
                        f"{state['settings']['daily_hours']} hrs/day."
                    ),
                    "details": {
                        "days_until_exam": state["settings"]["days_until_exam"],
                        "daily_hours": state["settings"]["daily_hours"],
                    },
                },
                {
                    "step": 2,
                    "agent": "Recommender",
                    "action": "recompute_urgency_and_priority",
                    "status": "completed",
                    "summary": f"Top priority remains '{state['topics'][0]['title']}' ({state['topics'][0]['priority_score']:.2f}).",
                    "details": {},
                },
                {
                    "step": 3,
                    "agent": "Planner",
                    "action": "rebalance_study_plan",
                    "status": "completed",
                    "summary": state["study_plan"]["what_changed"],
                    "details": {"total_minutes": state["study_plan"]["total_minutes"]},
                },
            ]
            state_store.save_trace(payload.course_id, f"settings_{uuid.uuid4().hex[:6]}", trace)
            return state_store.get_state(payload.course_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/reset-demo", response_model=StateResponse)
    def reset_demo(payload: ResetDemoRequest | None = None) -> dict:
        course_id = payload.course_id if payload else "dbms"
        try:
            return state_store.reset_course_demo(course_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(payload: ChatRequest) -> dict:
        try:
            return orchestrator.handle_chat(
                course_id=payload.course_id,
                message=payload.message,
                explicit_topic_id=payload.topic_id,
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/quiz/generate", response_model=QuizPayload)
    def quiz_generate(payload: QuizGenerateRequest) -> dict:
        try:
            return orchestrator.generate_quiz(
                course_id=payload.course_id,
                topic_id=payload.topic_id,
                count=payload.count,
            )
        except (FileNotFoundError, KeyError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/quiz/submit", response_model=QuizSubmitResponse)
    def quiz_submit(payload: QuizSubmitRequest) -> dict:
        try:
            return orchestrator.submit_quiz(
                course_id=payload.course_id,
                topic_id=payload.topic_id,
                questions=[q.model_dump() for q in payload.questions],
                answers=payload.answers,
            )
        except (FileNotFoundError, KeyError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return app


app = create_app()
