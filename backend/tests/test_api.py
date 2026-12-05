"""End-to-end API & schema contract tests covering the full ExamTriage AI demo flow."""

from __future__ import annotations

from fastapi.routing import APIRoute

from backend.app.db import StateStore
from backend.app.llm.client import LLMClient
from backend.app.main import create_app
from backend.app.models import (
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
from backend.app.rag.retriever import CourseRAGRegistry


def _routes_by_path(app) -> dict[str, APIRoute]:
    return {
        route.path: route
        for route in app.routes
        if isinstance(route, APIRoute)
    }


def _make_app(tmp_path):
    store = StateStore(db_path=tmp_path / "api_test.db")
    rag = CourseRAGRegistry()
    llm = LLMClient(provider="offline")
    return create_app(store=store, rag_registry=rag, llm_client=llm)


def test_full_end_to_end_demo_flow(tmp_path):
    app = _make_app(tmp_path)
    routes = _routes_by_path(app)

    # Verify all required PRD endpoints are registered
    for path in (
        "/api/state",
        "/api/settings",
        "/api/reset-demo",
        "/api/chat",
        "/api/quiz/generate",
        "/api/quiz/submit",
    ):
        assert path in routes

    # 1. Initial state
    raw_state = routes["/api/state"].endpoint(course_id="dbms")
    state = StateResponse.model_validate(raw_state).model_dump()
    assert state["course_id"] == "dbms"
    assert state["settings"]["days_until_exam"] == 5
    assert state["settings"]["daily_hours"] == 2.0
    assert state["topics"][0]["topic_id"] == "normalization"
    assert state["topics"][0]["mastery_score"] == 0.42

    # 2. Compound prompt: explain + test me
    raw_chat = routes["/api/chat"].endpoint(
        ChatRequest(
            course_id="dbms",
            message="I don't understand normalization—explain it and test me",
        )
    )
    chat_data = ChatResponse.model_validate(raw_chat).model_dump()
    assert "tutor" in chat_data["intent"]
    assert "quiz_generate" in chat_data["intent"]
    assert len(chat_data["citations"]) >= 1
    assert chat_data["quiz"] is not None
    assert chat_data["quiz"]["topic_id"] == "normalization"
    assert len(chat_data["quiz"]["questions"]) == 3
    trace_agents = [ev["agent"] for ev in chat_data["trace_events"]]
    assert "Orchestrator" in trace_agents
    assert "RAG" in trace_agents
    assert "Tutor" in trace_agents
    assert "Assessment" in trace_agents

    # 3. Submit quiz (2 wrong, 1 right => mastery drops & priority/plan rebalance)
    questions = chat_data["quiz"]["questions"]
    answers = {
        questions[0]["question_id"]: questions[0]["correct_answer"],
        questions[1]["question_id"]: "wrong_option_1",
        questions[2]["question_id"]: "wrong_option_2",
    }
    raw_submit = routes["/api/quiz/submit"].endpoint(
        QuizSubmitRequest(
            course_id="dbms",
            topic_id="normalization",
            questions=questions,
            answers=answers,
        )
    )
    submit_data = QuizSubmitResponse.model_validate(raw_submit).model_dump()
    assert submit_data["result"]["correct_count"] == 1
    assert submit_data["result"]["total_count"] == 3
    assert submit_data["result"]["new_mastery"] < submit_data["result"]["old_mastery"]
    assert [ev["agent"] for ev in submit_data["trace_events"]] == [
        "Assessment",
        "Mastery",
        "Recommender",
        "Planner",
    ]
    assert "what_changed" in submit_data["state"]["study_plan"]

    # 4. Update settings
    raw_settings = routes["/api/settings"].endpoint(
        UpdateSettingsRequest(course_id="dbms", days_until_exam=3, daily_hours=3.0)
    )
    settings_data = StateResponse.model_validate(raw_settings).model_dump()
    assert settings_data["settings"]["days_until_exam"] == 3
    assert settings_data["settings"]["daily_hours"] == 3.0
    assert settings_data["study_plan"]["total_minutes"] == 540

    # 5. Reset demo
    raw_reset = routes["/api/reset-demo"].endpoint(ResetDemoRequest(course_id="dbms"))
    reset_data = StateResponse.model_validate(raw_reset).model_dump()
    assert reset_data["settings"]["days_until_exam"] == 5
    assert reset_data["topics"][0]["mastery_score"] == 0.42


def test_recommend_and_plan_chat_intents_and_standalone_quiz(tmp_path):
    app = _make_app(tmp_path)
    routes = _routes_by_path(app)

    rec_raw = routes["/api/chat"].endpoint(
        ChatRequest(course_id="dbms", message="What should I study next?")
    )
    rec_data = ChatResponse.model_validate(rec_raw).model_dump()
    assert "recommend" in rec_data["intent"]
    assert rec_data["recommended_quiz_topic"] == "normalization"

    plan_raw = routes["/api/chat"].endpoint(
        ChatRequest(course_id="dbms", message="Update my study plan")
    )
    plan_data = ChatResponse.model_validate(plan_raw).model_dump()
    assert "plan" in plan_data["intent"]

    qgen_raw = routes["/api/quiz/generate"].endpoint(
        QuizGenerateRequest(course_id="dbms", topic_id="transactions", count=3)
    )
    qgen_data = QuizPayload.model_validate(qgen_raw).model_dump()
    assert qgen_data["topic_id"] == "transactions"
    assert len(qgen_data["questions"]) == 3
