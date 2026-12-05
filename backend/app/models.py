"""Pydantic schemas for ExamTriage AI API and domain objects."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class PriorityBreakdown(BaseModel):
    weakness: float
    exam_weight: float
    urgency: float
    prereq_boost: float
    downstream_impacted: list[str] = Field(default_factory=list)


class TopicStateOut(BaseModel):
    topic_id: str
    title: str
    module: str
    exam_weight: float
    prerequisites: list[str]
    subtopics: list[str] = Field(default_factory=list)
    mastery_score: float
    previous_mastery: float
    mastery_delta: float
    priority_score: float
    priority_rank: int
    priority_breakdown: PriorityBreakdown
    weak_subtopics: list[str] = Field(default_factory=list)
    readiness_label: str


class StudyBlock(BaseModel):
    topic_id: str
    topic_title: str
    minutes: int
    block_type: Literal["Concept Review", "Targeted Practice", "Micro-Quiz Check"]
    priority_score: float
    focus_subtopics: list[str] = Field(default_factory=list)


class StudyDay(BaseModel):
    day: int
    label: str
    total_minutes: int
    blocks: list[StudyBlock]


class StudyPlanOut(BaseModel):
    course_id: str
    days_until_exam: int
    daily_hours: float
    total_minutes: int
    days: list[StudyDay]
    topic_minutes: dict[str, int]
    what_changed: str


class ExamSettingsOut(BaseModel):
    course_id: str
    course_code: str
    course_name: str
    days_until_exam: int
    daily_hours: float
    llm_provider: str
    llm_model: str


class TraceEvent(BaseModel):
    step: int
    agent: str
    action: str
    status: Literal["completed", "fallback", "skipped", "info"] = "completed"
    summary: str
    details: dict[str, Any] = Field(default_factory=dict)


class StateResponse(BaseModel):
    course_id: str
    settings: ExamSettingsOut
    topics: list[TopicStateOut]
    study_plan: StudyPlanOut
    recent_trace: list[TraceEvent] = Field(default_factory=list)
    next_recommendation: dict[str, Any] = Field(default_factory=dict)


class UpdateSettingsRequest(BaseModel):
    course_id: str = "dbms"
    days_until_exam: Optional[int] = Field(default=None, ge=1, le=60)
    daily_hours: Optional[float] = Field(default=None, ge=0.5, le=16.0)


class ResetDemoRequest(BaseModel):
    course_id: str = "dbms"


class Citation(BaseModel):
    chunk_id: str
    source_file: str
    section: str
    topic_id: str
    score: float
    snippet: str


class QuizQuestion(BaseModel):
    question_id: str
    topic_id: str
    subtopic: str
    question_type: Literal["mcq", "short_answer"] = "mcq"
    prompt: str
    options: list[str] = Field(default_factory=list)
    correct_answer: str
    explanation: str
    keywords: list[str] = Field(default_factory=list)


class QuizPayload(BaseModel):
    quiz_id: str
    course_id: str
    topic_id: str
    topic_title: str
    questions: list[QuizQuestion]


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    course_id: str = "dbms"
    topic_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    intent: str
    adaptive_level: str
    citations: list[Citation] = Field(default_factory=list)
    recommended_quiz_topic: Optional[str] = None
    quiz: Optional[QuizPayload] = None
    state: StateResponse
    trace_events: list[TraceEvent]


class QuizGenerateRequest(BaseModel):
    course_id: str = "dbms"
    topic_id: str
    count: int = Field(default=3, ge=1, le=5)


class QuizSubmitRequest(BaseModel):
    course_id: str = "dbms"
    topic_id: str
    questions: list[QuizQuestion]
    answers: dict[str, str]


class QuestionEvaluation(BaseModel):
    question_id: str
    subtopic: str
    is_correct: bool
    user_answer: str
    correct_answer: str
    explanation: str


class QuizResultOut(BaseModel):
    course_id: str
    topic_id: str
    topic_title: str
    correct_count: int
    total_count: int
    score_ratio: float
    old_mastery: float
    new_mastery: float
    mastery_delta: float
    newly_flagged_subtopics: list[str]
    evaluations: list[QuestionEvaluation]


class QuizSubmitResponse(BaseModel):
    result: QuizResultOut
    state: StateResponse
    trace_events: list[TraceEvent]
