"""Course-agnostic Agentic Orchestrator coordinating RAG, Tutor, Assessment, Recommender, and Planner."""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any, Optional

from ..config import DATA_DIR
from ..core.mastery import update_mastery
from ..db import StateStore
from ..llm.client import LLMClient
from ..rag.retriever import CourseRAGRegistry


def _adaptive_level(mastery_score: float) -> str:
    if mastery_score < 0.55:
        return "Foundational"
    if mastery_score < 0.78:
        return "Intermediate"
    return "Exam-Ready"


class ExamTriageOrchestrator:
    """Routes requests across Tutor, Assessment, Recommender, and Planner with full trace logging."""

    def __init__(
        self,
        store: StateStore,
        rag_registry: CourseRAGRegistry,
        llm_client: LLMClient,
        data_dir: Path = DATA_DIR,
    ) -> None:
        self.store = store
        self.rag = rag_registry
        self.llm = llm_client
        self.data_dir = Path(data_dir)

    def _resolve_topic(
        self,
        message: str,
        topics: list[dict[str, Any]],
        explicit_topic_id: Optional[str],
        default_topic_id: Optional[str],
    ) -> Optional[dict[str, Any]]:
        by_id = {t["topic_id"]: t for t in topics}
        if explicit_topic_id and explicit_topic_id in by_id:
            return by_id[explicit_topic_id]

        msg_low = message.lower()
        msg_tokens = set(re.findall(r"[a-z0-9_+]+", msg_low))
        best_topic: Optional[dict[str, Any]] = None
        best_score = 0

        for topic in topics:
            score = 0
            tid_phrase = topic["topic_id"].replace("_", " ")
            if tid_phrase in msg_low or topic["topic_id"] in msg_low:
                score += 6
            for word in re.findall(r"[a-z0-9_+]+", topic["title"].lower()):
                if len(word) >= 3 and word in msg_tokens:
                    score += 3
            for sub in topic.get("subtopics", []):
                sub_low = sub.lower()
                if sub_low in msg_low:
                    score += 5
                for word in re.findall(r"[a-z0-9_+]+", sub_low):
                    if len(word) >= 3 and word in msg_tokens:
                        score += 1
            if score > best_score:
                best_score = score
                best_topic = topic

        if best_topic is not None and best_score >= 2:
            return best_topic
        if default_topic_id and default_topic_id in by_id:
            return by_id[default_topic_id]
        return topics[0] if topics else None

    def _detect_intents(self, message: str) -> list[str]:
        msg = message.lower()
        intents: list[str] = []

        wants_quiz = any(
            kw in msg
            for kw in ("quiz", "test me", "test my", "practice", "mcq", "check me", "questions")
        )
        wants_plan = any(
            kw in msg
            for kw in ("study plan", "schedule", "rebalance", "timetable", "update my plan", "days")
        )
        wants_recommend = any(
            kw in msg
            for kw in (
                "what should i study",
                "study next",
                "recommend",
                "priority",
                "what next",
                "focus next",
            )
        )
        wants_tutor = any(
            kw in msg
            for kw in (
                "explain",
                "don't understand",
                "do not understand",
                "what is",
                "how does",
                "why",
                "difference",
                "vs",
                "help me with",
                "teach",
                "clarify",
            )
        )

        if wants_tutor:
            intents.append("tutor")
        if wants_quiz:
            intents.append("quiz_generate")
        if wants_recommend:
            intents.append("recommend")
        if wants_plan:
            intents.append("plan")

        if not intents:
            intents.append("tutor")
        return intents

    def _load_quiz_bank(self, course_id: str) -> dict[str, list[dict[str, Any]]]:
        bank_path = self.data_dir / course_id / "quiz_bank.json"
        if not bank_path.exists():
            return {}
        return json.loads(bank_path.read_text(encoding="utf-8"))

    def _build_quiz_questions(
        self,
        course_id: str,
        topic: dict[str, Any],
        count: int,
        chunks: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], str]:
        """Generate grounded quiz questions via Ollama or deterministic course bank/RAG fallback."""
        llm_questions, llm_err = self.llm.generate_quiz_with_llm(topic, chunks, count)
        if llm_questions:
            return llm_questions, "llm"

        bank = self._load_quiz_bank(course_id).get(topic["topic_id"], [])
        if bank:
            weak_lower = {w.lower() for w in topic.get("weak_subtopics", [])}
            prioritized = sorted(
                bank,
                key=lambda q: (0 if q.get("subtopic", "").lower() in weak_lower else 1),
            )
            selected = []
            for item in prioritized[:count]:
                selected.append(
                    {
                        "question_id": item["question_id"],
                        "topic_id": topic["topic_id"],
                        "subtopic": item["subtopic"],
                        "question_type": item.get("question_type", "mcq"),
                        "prompt": item["prompt"],
                        "options": item.get("options", []),
                        "correct_answer": item["correct_answer"],
                        "explanation": item["explanation"],
                        "keywords": item.get("keywords", []),
                    }
                )
            return selected, f"course_bank ({llm_err or 'offline'})"

        # Purely generic fallback from RAG chunks if a new course has no quiz_bank.json
        synthesized: list[dict[str, Any]] = []
        subtopics = topic.get("subtopics") or [topic["title"]]
        for idx in range(count):
            sub = subtopics[idx % len(subtopics)]
            snippet = chunks[idx % len(chunks)]["snippet"] if chunks else topic["title"]
            synthesized.append(
                {
                    "question_id": f"{topic['topic_id']}_gen_{idx + 1}",
                    "topic_id": topic["topic_id"],
                    "subtopic": sub,
                    "question_type": "short_answer",
                    "prompt": f"Briefly explain '{sub}' in the context of {topic['title']}.",
                    "options": [],
                    "correct_answer": snippet[:160],
                    "explanation": f"Grounded in course section: {snippet[:180]}",
                    "keywords": [w for w in re.findall(r"[a-z0-9]+", sub.lower()) if len(w) > 3],
                }
            )
        return synthesized, "rag_synthesis"

    def handle_chat(
        self,
        course_id: str,
        message: str,
        explicit_topic_id: Optional[str] = None,
    ) -> dict[str, Any]:
        turn_id = str(uuid.uuid4())[:8]
        state = self.store.get_state(course_id)
        topics = state["topics"]
        rec = state["next_recommendation"]

        intents = self._detect_intents(message)
        target_topic = self._resolve_topic(
            message=message,
            topics=topics,
            explicit_topic_id=explicit_topic_id,
            default_topic_id=rec.get("topic_id"),
        )
        assert target_topic is not None, f"No topics available for course '{course_id}'"

        trace_events: list[dict[str, Any]] = [
            {
                "step": 1,
                "agent": "Orchestrator",
                "action": "route_intent",
                "status": "completed",
                "summary": (
                    f"Detected intent(s) {intents} for topic '{target_topic['title']}' "
                    f"(mastery {round(target_topic['mastery_score'] * 100)}%)."
                ),
                "details": {
                    "intents": intents,
                    "topic_id": target_topic["topic_id"],
                    "explicit_topic_id": explicit_topic_id,
                },
            }
        ]

        # Retrieve RAG chunks whenever tutor or quiz is involved
        chunks: list[dict[str, Any]] = []
        if "tutor" in intents or "quiz_generate" in intents:
            chunks = self.rag.retrieve(
                course_id=course_id,
                query=f"{message} {target_topic['title']}",
                top_k=4,
                topic_id=target_topic["topic_id"],
            )
            trace_events.append(
                {
                    "step": len(trace_events) + 1,
                    "agent": "RAG",
                    "action": "retrieve_course_context",
                    "status": "completed",
                    "summary": f"Retrieved {len(chunks)} grounded chunk(s) for '{target_topic['topic_id']}'.",
                    "details": {
                        "sources": [f"{c['source_file']} :: {c['section']}" for c in chunks]
                    },
                }
            )

        adaptive_level = _adaptive_level(float(target_topic["mastery_score"]))
        reply_sections: list[str] = []
        quiz_payload: Optional[dict[str, Any]] = None
        recommended_quiz_topic: Optional[str] = rec.get("suggested_quiz_topic")

        if "tutor" in intents:
            tutor_text, used_llm, fallback_reason = self.llm.generate_tutor_explanation(
                question=message,
                topic=target_topic,
                adaptive_level=adaptive_level,
                chunks=chunks,
            )
            reply_sections.append(tutor_text)
            trace_events.append(
                {
                    "step": len(trace_events) + 1,
                    "agent": "Tutor",
                    "action": "grounded_explanation",
                    "status": "completed" if used_llm else "fallback",
                    "summary": (
                        f"Generated {adaptive_level} explanation via {self.llm.model}."
                        if used_llm
                        else f"Generated {adaptive_level} explanation via RAG synthesis fallback."
                    ),
                    "details": {
                        "adaptive_level": adaptive_level,
                        "used_llm": used_llm,
                        "fallback_reason": fallback_reason,
                    },
                }
            )

        if "recommend" in intents:
            reasons_md = "\n".join(f"- {r}" for r in rec.get("reasons", []))
            reply_sections.append(
                f"### Recommended Next Study Focus: {rec['topic_title']}\n\n"
                f"{reasons_md}\n\n"
                f"**Immediate Action:** {rec['recommended_action']}"
            )
            trace_events.append(
                {
                    "step": len(trace_events) + 1,
                    "agent": "Recommender",
                    "action": "recommend_next_topic",
                    "status": "completed",
                    "summary": f"Recommended '{rec['topic_title']}' (priority {rec['priority_score']:.2f}).",
                    "details": {"topic_id": rec["topic_id"], "reasons": rec["reasons"]},
                }
            )

        if "plan" in intents:
            state = self.store.rebuild_and_persist_plan(
                course_id,
                trigger_reason="Rebalanced schedule on student request.",
            )
            plan = state["study_plan"]
            day1_summary = ""
            if plan["days"] and plan["days"][0]["blocks"]:
                blocks_str = ", ".join(
                    f"{b['topic_title']} ({b['minutes']}m {b['block_type']})"
                    for b in plan["days"][0]["blocks"]
                )
                day1_summary = f"\n\n**Day 1 Focus:** {blocks_str}"
            reply_sections.append(
                f"### Study Plan Rebalanced ({plan['days_until_exam']} days × {plan['daily_hours']}h/day)\n\n"
                f"{plan['what_changed']}{day1_summary}"
            )
            trace_events.append(
                {
                    "step": len(trace_events) + 1,
                    "agent": "Planner",
                    "action": "rebalance_study_plan",
                    "status": "completed",
                    "summary": plan["what_changed"],
                    "details": {"topic_minutes": plan["topic_minutes"]},
                }
            )

        if "quiz_generate" in intents:
            questions, source_mode = self._build_quiz_questions(
                course_id=course_id,
                topic=target_topic,
                count=3,
                chunks=chunks,
            )
            quiz_payload = {
                "quiz_id": f"quiz_{turn_id}",
                "course_id": course_id,
                "topic_id": target_topic["topic_id"],
                "topic_title": target_topic["title"],
                "questions": questions,
            }
            recommended_quiz_topic = target_topic["topic_id"]
            if "tutor" not in intents:
                reply_sections.append(
                    f"I prepared a **{len(questions)}-question diagnostic micro-quiz** on "
                    f"**{target_topic['title']}** targeting your active gaps. Submit it below to update mastery and rebalance your plan."
                )
            else:
                reply_sections.append(
                    f"---\nI also generated a **{len(questions)}-question micro-quiz** on "
                    f"**{target_topic['title']}** below so you can verify these concepts right away."
                )
            trace_events.append(
                {
                    "step": len(trace_events) + 1,
                    "agent": "Assessment",
                    "action": "generate_micro_quiz",
                    "status": "completed" if source_mode == "llm" else "fallback",
                    "summary": f"Generated {len(questions)} questions for '{target_topic['topic_id']}' ({source_mode}).",
                    "details": {
                        "subtopics_tested": [q["subtopic"] for q in questions],
                    },
                }
            )

        citations = [
            {
                "chunk_id": c["chunk_id"],
                "source_file": c["source_file"],
                "section": c["section"],
                "topic_id": c["topic_id"],
                "score": c["score"],
                "snippet": c["snippet"],
            }
            for c in chunks
        ]

        self.store.save_trace(course_id, turn_id, trace_events)
        updated_state = self.store.get_state(course_id)

        return {
            "reply": "\n\n".join(reply_sections),
            "intent": "+".join(intents),
            "adaptive_level": adaptive_level,
            "citations": citations,
            "recommended_quiz_topic": recommended_quiz_topic,
            "quiz": quiz_payload,
            "state": updated_state,
            "trace_events": trace_events,
        }

    def generate_quiz(
        self, course_id: str, topic_id: str, count: int = 3
    ) -> dict[str, Any]:
        state = self.store.get_state(course_id)
        topic = next((t for t in state["topics"] if t["topic_id"] == topic_id), None)
        if topic is None:
            raise KeyError(f"Topic '{topic_id}' not found in course '{course_id}'")

        chunks = self.rag.retrieve(
            course_id=course_id,
            query=f"{topic['title']} {' '.join(topic.get('weak_subtopics', []))}",
            top_k=3,
            topic_id=topic_id,
        )
        questions, source_mode = self._build_quiz_questions(
            course_id=course_id,
            topic=topic,
            count=count,
            chunks=chunks,
        )
        turn_id = str(uuid.uuid4())[:8]
        trace_events = [
            {
                "step": 1,
                "agent": "RAG",
                "action": "retrieve_quiz_context",
                "status": "completed",
                "summary": f"Retrieved {len(chunks)} chunks for '{topic['title']}'.",
                "details": {"topic_id": topic_id},
            },
            {
                "step": 2,
                "agent": "Assessment",
                "action": "generate_micro_quiz",
                "status": "completed" if source_mode == "llm" else "fallback",
                "summary": f"Built {len(questions)}-question micro-quiz ({source_mode}).",
                "details": {"subtopics": [q["subtopic"] for q in questions]},
            },
        ]
        self.store.save_trace(course_id, turn_id, trace_events)
        return {
            "quiz_id": f"quiz_{turn_id}",
            "course_id": course_id,
            "topic_id": topic_id,
            "topic_title": topic["title"],
            "questions": questions,
        }

    def submit_quiz(
        self,
        course_id: str,
        topic_id: str,
        questions: list[dict[str, Any]],
        answers: dict[str, str],
    ) -> dict[str, Any]:
        if not questions:
            raise ValueError("Quiz submission must include at least one question.")

        turn_id = str(uuid.uuid4())[:8]
        state_before = self.store.get_state(course_id)
        topic_before = next(
            (t for t in state_before["topics"] if t["topic_id"] == topic_id), None
        )
        if topic_before is None:
            raise KeyError(f"Topic '{topic_id}' not found in course '{course_id}'")

        evaluations: list[dict[str, Any]] = []
        missed_subtopics: list[str] = []
        passed_subtopics: list[str] = []
        correct_count = 0

        for q in questions:
            qid = q["question_id"]
            user_ans = str(answers.get(qid, "")).strip()
            correct_ans = str(q["correct_answer"]).strip()

            if q.get("question_type", "mcq") == "mcq":
                is_correct = user_ans.lower() == correct_ans.lower()
            else:
                keywords = [k.lower() for k in q.get("keywords", []) if k]
                if keywords:
                    hits = sum(1 for kw in keywords if kw in user_ans.lower())
                    is_correct = hits >= max(1, len(keywords) // 2)
                else:
                    is_correct = bool(user_ans) and (
                        user_ans.lower() in correct_ans.lower()
                        or correct_ans.lower() in user_ans.lower()
                    )

            if is_correct:
                correct_count += 1
                passed_subtopics.append(q["subtopic"])
            else:
                missed_subtopics.append(q["subtopic"])

            evaluations.append(
                {
                    "question_id": qid,
                    "subtopic": q["subtopic"],
                    "is_correct": is_correct,
                    "user_answer": user_ans or "(No answer)",
                    "correct_answer": correct_ans,
                    "explanation": q["explanation"],
                }
            )

        total_count = len(questions)
        score_ratio = round(correct_count / total_count, 4)
        old_mastery = float(topic_before["mastery_score"])

        new_mastery, applied_delta, updated_weak, newly_flagged = update_mastery(
            current_mastery=old_mastery,
            score_ratio=score_ratio,
            existing_weak_subtopics=list(topic_before.get("weak_subtopics", [])),
            missed_subtopics=missed_subtopics,
            passed_subtopics=passed_subtopics,
        )

        sign = "+" if applied_delta >= 0 else ""
        trigger_reason = (
            f"Quiz on {topic_before['title']} scored {correct_count}/{total_count} "
            f"({round(score_ratio * 100)}%); mastery moved {round(old_mastery * 100)}% → "
            f"{round(new_mastery * 100)}% ({sign}{round(applied_delta * 100, 1)}%)."
        )
        updated_state = self.store.update_topic_mastery(
            course_id=course_id,
            topic_id=topic_id,
            new_mastery=new_mastery,
            weak_subtopics=updated_weak,
            trigger_reason=trigger_reason,
        )

        new_top = updated_state["topics"][0]
        trace_events = [
            {
                "step": 1,
                "agent": "Assessment",
                "action": "evaluate_quiz_answers",
                "status": "completed",
                "summary": f"Graded {correct_count}/{total_count} correct ({round(score_ratio * 100)}%) on '{topic_before['title']}'.",
                "details": {
                    "missed_subtopics": missed_subtopics,
                    "passed_subtopics": passed_subtopics,
                },
            },
            {
                "step": 2,
                "agent": "Mastery",
                "action": "update_mastery_and_gaps",
                "status": "completed",
                "summary": (
                    f"Mastery updated {old_mastery:.2f} → {new_mastery:.2f} (delta {sign}{applied_delta:.3f}); "
                    f"active weak subtopics: {updated_weak or ['none']}."
                ),
                "details": {
                    "old_mastery": old_mastery,
                    "new_mastery": new_mastery,
                    "delta": applied_delta,
                    "newly_flagged": newly_flagged,
                    "weak_subtopics": updated_weak,
                },
            },
            {
                "step": 3,
                "agent": "Recommender",
                "action": "recalculate_priority_scores",
                "status": "completed",
                "summary": (
                    f"Recalculated prerequisite-aware priorities; top priority is now "
                    f"'{new_top['title']}' ({new_top['priority_score']:.2f})."
                ),
                "details": {
                    "ranking": [
                        {"topic_id": t["topic_id"], "priority_score": t["priority_score"]}
                        for t in updated_state["topics"]
                    ]
                },
            },
            {
                "step": 4,
                "agent": "Planner",
                "action": "rebalance_study_plan",
                "status": "completed",
                "summary": updated_state["study_plan"]["what_changed"],
                "details": {
                    "topic_minutes": updated_state["study_plan"]["topic_minutes"],
                },
            },
        ]

        self.store.save_trace(course_id, turn_id, trace_events)
        final_state = self.store.get_state(course_id)

        return {
            "result": {
                "course_id": course_id,
                "topic_id": topic_id,
                "topic_title": topic_before["title"],
                "correct_count": correct_count,
                "total_count": total_count,
                "score_ratio": score_ratio,
                "old_mastery": old_mastery,
                "new_mastery": new_mastery,
                "mastery_delta": applied_delta,
                "newly_flagged_subtopics": newly_flagged,
                "evaluations": evaluations,
            },
            "state": final_state,
            "trace_events": trace_events,
        }
