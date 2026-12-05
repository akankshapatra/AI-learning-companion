"""SQLite persistence and course-agnostic state management."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from .config import DATA_DIR, DB_PATH, LLM_PROVIDER, OLLAMA_MODEL
from .core.planner import generate_study_plan
from .core.priority import compute_priorities
from .core.recommender import build_recommendation


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class StateStore:
    """Course-agnostic SQLite store for ExamTriage AI."""

    def __init__(self, db_path: Path = DB_PATH, data_dir: Path = DATA_DIR) -> None:
        self.db_path = Path(db_path)
        self.data_dir = Path(data_dir)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS courses (
                    course_id TEXT PRIMARY KEY,
                    course_code TEXT NOT NULL,
                    course_name TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS topics (
                    course_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    module TEXT NOT NULL,
                    exam_weight REAL NOT NULL,
                    prerequisites_json TEXT NOT NULL,
                    subtopics_json TEXT NOT NULL,
                    base_mastery REAL NOT NULL,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (course_id, topic_id)
                );

                CREATE TABLE IF NOT EXISTS student_settings (
                    course_id TEXT PRIMARY KEY,
                    days_until_exam INTEGER NOT NULL,
                    daily_hours REAL NOT NULL,
                    last_plan_json TEXT,
                    what_changed TEXT
                );

                CREATE TABLE IF NOT EXISTS topic_state (
                    course_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    mastery_score REAL NOT NULL,
                    previous_mastery REAL NOT NULL,
                    weak_subtopics_json TEXT NOT NULL,
                    last_updated TEXT NOT NULL,
                    PRIMARY KEY (course_id, topic_id)
                );

                CREATE TABLE IF NOT EXISTS trace_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    course_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    step_order INTEGER NOT NULL,
                    agent TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _load_course_seed(self, course_id: str) -> dict[str, Any]:
        seed_path = self.data_dir / course_id / "course.json"
        if not seed_path.exists():
            raise FileNotFoundError(f"Course seed not found for course_id='{course_id}' at {seed_path}")
        return json.loads(seed_path.read_text(encoding="utf-8"))

    def ensure_course_seeded(self, course_id: str) -> None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT course_id FROM courses WHERE course_id = ?", (course_id,)
            ).fetchone()
            if row is not None:
                return
        self.reset_course_demo(course_id)

    def reset_course_demo(self, course_id: str) -> dict[str, Any]:
        seed = self._load_course_seed(course_id)
        now = _utc_now()
        default_weak: dict[str, list[str]] = seed.get("default_weak_subtopics", {})
        days_until_exam = int(seed.get("default_days_until_exam", 5))
        daily_hours = float(seed.get("default_daily_hours", 2.0))

        with self._connect() as conn:
            conn.execute("DELETE FROM topics WHERE course_id = ?", (course_id,))
            conn.execute("DELETE FROM topic_state WHERE course_id = ?", (course_id,))
            conn.execute("DELETE FROM student_settings WHERE course_id = ?", (course_id,))
            conn.execute("DELETE FROM trace_logs WHERE course_id = ?", (course_id,))
            conn.execute("DELETE FROM courses WHERE course_id = ?", (course_id,))

            conn.execute(
                "INSERT INTO courses (course_id, course_code, course_name) VALUES (?, ?, ?)",
                (course_id, seed["course_code"], seed["course_name"]),
            )
            conn.execute(
                """
                INSERT INTO student_settings (course_id, days_until_exam, daily_hours, last_plan_json, what_changed)
                VALUES (?, ?, ?, NULL, NULL)
                """,
                (course_id, days_until_exam, daily_hours),
            )

            for idx, topic in enumerate(seed["topics"]):
                tid = topic["topic_id"]
                base_mastery = float(topic["base_mastery"])
                conn.execute(
                    """
                    INSERT INTO topics (
                        course_id, topic_id, title, module, exam_weight,
                        prerequisites_json, subtopics_json, base_mastery, sort_order
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        course_id,
                        tid,
                        topic["title"],
                        topic["module"],
                        float(topic["exam_weight"]),
                        json.dumps(topic.get("prerequisites", [])),
                        json.dumps(topic.get("subtopics", [])),
                        base_mastery,
                        idx,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO topic_state (
                        course_id, topic_id, mastery_score, previous_mastery,
                        weak_subtopics_json, last_updated
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        course_id,
                        tid,
                        base_mastery,
                        base_mastery,
                        json.dumps(default_weak.get(tid, [])),
                        now,
                    ),
                )

        # Build initial plan and seed trace
        state = self.rebuild_and_persist_plan(
            course_id,
            trigger_reason="Demo preset initialized with seeded mastery and prerequisite weights.",
        )
        self.save_trace(
            course_id,
            "demo-init",
            [
                {
                    "step": 1,
                    "agent": "Orchestrator",
                    "action": "initialize_course_state",
                    "status": "completed",
                    "summary": f"Loaded course '{course_id}' with {len(state['topics'])} topics.",
                    "details": {
                        "days_until_exam": days_until_exam,
                        "daily_hours": daily_hours,
                    },
                },
                {
                    "step": 2,
                    "agent": "Recommender",
                    "action": "rank_topics_by_priority",
                    "status": "completed",
                    "summary": (
                        f"Top priority: {state['topics'][0]['title']} "
                        f"(score {state['topics'][0]['priority_score']:.2f})."
                    ),
                    "details": {"top_topic": state["topics"][0]["topic_id"]},
                },
                {
                    "step": 3,
                    "agent": "Planner",
                    "action": "generate_initial_schedule",
                    "status": "completed",
                    "summary": state["study_plan"]["what_changed"],
                    "details": {"total_minutes": state["study_plan"]["total_minutes"]},
                },
            ],
        )
        return self.get_state(course_id)

    def _fetch_raw_topics_and_settings(
        self, course_id: str
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        self.ensure_course_seeded(course_id)
        with self._connect() as conn:
            course_row = conn.execute(
                """
                SELECT c.course_id, c.course_code, c.course_name,
                       s.days_until_exam, s.daily_hours, s.last_plan_json, s.what_changed
                FROM courses c
                JOIN student_settings s ON c.course_id = s.course_id
                WHERE c.course_id = ?
                """,
                (course_id,),
            ).fetchone()
            if course_row is None:
                raise KeyError(f"Course '{course_id}' not found")

            topic_rows = conn.execute(
                """
                SELECT t.topic_id, t.title, t.module, t.exam_weight,
                       t.prerequisites_json, t.subtopics_json, t.base_mastery,
                       ts.mastery_score, ts.previous_mastery, ts.weak_subtopics_json
                FROM topics t
                JOIN topic_state ts
                  ON t.course_id = ts.course_id AND t.topic_id = ts.topic_id
                WHERE t.course_id = ?
                ORDER BY t.sort_order ASC
                """,
                (course_id,),
            ).fetchall()

        settings = dict(course_row)
        topics = [
            {
                "topic_id": r["topic_id"],
                "title": r["title"],
                "module": r["module"],
                "exam_weight": float(r["exam_weight"]),
                "prerequisites": json.loads(r["prerequisites_json"]),
                "subtopics": json.loads(r["subtopics_json"]),
                "base_mastery": float(r["base_mastery"]),
                "mastery_score": float(r["mastery_score"]),
                "previous_mastery": float(r["previous_mastery"]),
                "weak_subtopics": json.loads(r["weak_subtopics_json"]),
            }
            for r in topic_rows
        ]
        return settings, topics

    def rebuild_and_persist_plan(
        self,
        course_id: str,
        trigger_reason: Optional[str] = None,
    ) -> dict[str, Any]:
        settings, raw_topics = self._fetch_raw_topics_and_settings(course_id)
        ranked = compute_priorities(raw_topics, int(settings["days_until_exam"]))
        previous_plan = (
            json.loads(settings["last_plan_json"]) if settings.get("last_plan_json") else None
        )
        plan = generate_study_plan(
            course_id=course_id,
            ranked_topics=ranked,
            days_until_exam=int(settings["days_until_exam"]),
            daily_hours=float(settings["daily_hours"]),
            previous_plan=previous_plan,
            trigger_reason=trigger_reason,
        )
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE student_settings
                SET last_plan_json = ?, what_changed = ?
                WHERE course_id = ?
                """,
                (json.dumps(plan), plan["what_changed"], course_id),
            )
        return self.get_state(course_id)

    def update_settings(
        self,
        course_id: str,
        days_until_exam: Optional[int] = None,
        daily_hours: Optional[float] = None,
    ) -> dict[str, Any]:
        settings, _ = self._fetch_raw_topics_and_settings(course_id)
        new_days = int(days_until_exam) if days_until_exam is not None else int(settings["days_until_exam"])
        new_hours = float(daily_hours) if daily_hours is not None else float(settings["daily_hours"])

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE student_settings
                SET days_until_exam = ?, daily_hours = ?
                WHERE course_id = ?
                """,
                (new_days, new_hours, course_id),
            )

        return self.rebuild_and_persist_plan(
            course_id,
            trigger_reason=f"Exam horizon updated to {new_days} days at {new_hours:.1f}h/day.",
        )

    def update_topic_mastery(
        self,
        course_id: str,
        topic_id: str,
        new_mastery: float,
        weak_subtopics: list[str],
        trigger_reason: Optional[str] = None,
    ) -> dict[str, Any]:
        self.ensure_course_seeded(course_id)
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT mastery_score FROM topic_state
                WHERE course_id = ? AND topic_id = ?
                """,
                (course_id, topic_id),
            ).fetchone()
            if row is None:
                raise KeyError(f"Topic '{topic_id}' not found in course '{course_id}'")
            old_mastery = float(row["mastery_score"])
            conn.execute(
                """
                UPDATE topic_state
                SET previous_mastery = ?, mastery_score = ?, weak_subtopics_json = ?, last_updated = ?
                WHERE course_id = ? AND topic_id = ?
                """,
                (
                    old_mastery,
                    float(new_mastery),
                    json.dumps(weak_subtopics),
                    _utc_now(),
                    course_id,
                    topic_id,
                ),
            )

        return self.rebuild_and_persist_plan(course_id, trigger_reason=trigger_reason)

    def save_trace(
        self, course_id: str, turn_id: str, trace_events: list[dict[str, Any]]
    ) -> None:
        now = _utc_now()
        with self._connect() as conn:
            for ev in trace_events:
                conn.execute(
                    """
                    INSERT INTO trace_logs (
                        course_id, turn_id, step_order, agent, action, status, summary, details_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        course_id,
                        turn_id,
                        int(ev["step"]),
                        ev["agent"],
                        ev["action"],
                        ev.get("status", "completed"),
                        ev["summary"],
                        json.dumps(ev.get("details", {})),
                        now,
                    ),
                )

    def get_latest_trace(self, course_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            last_row = conn.execute(
                """
                SELECT turn_id FROM trace_logs
                WHERE course_id = ?
                ORDER BY id DESC LIMIT 1
                """,
                (course_id,),
            ).fetchone()
            if last_row is None:
                return []
            rows = conn.execute(
                """
                SELECT step_order, agent, action, status, summary, details_json
                FROM trace_logs
                WHERE course_id = ? AND turn_id = ?
                ORDER BY step_order ASC, id ASC
                """,
                (course_id, last_row["turn_id"]),
            ).fetchall()

        return [
            {
                "step": int(r["step_order"]),
                "agent": r["agent"],
                "action": r["action"],
                "status": r["status"],
                "summary": r["summary"],
                "details": json.loads(r["details_json"]),
            }
            for r in rows
        ]

    def get_state(self, course_id: str) -> dict[str, Any]:
        settings, raw_topics = self._fetch_raw_topics_and_settings(course_id)
        ranked = compute_priorities(raw_topics, int(settings["days_until_exam"]))

        if settings.get("last_plan_json"):
            plan = json.loads(settings["last_plan_json"])
        else:
            plan = generate_study_plan(
                course_id=course_id,
                ranked_topics=ranked,
                days_until_exam=int(settings["days_until_exam"]),
                daily_hours=float(settings["daily_hours"]),
            )

        recommendation = build_recommendation(ranked)
        recent_trace = self.get_latest_trace(course_id)

        return {
            "course_id": course_id,
            "settings": {
                "course_id": course_id,
                "course_code": settings["course_code"],
                "course_name": settings["course_name"],
                "days_until_exam": int(settings["days_until_exam"]),
                "daily_hours": float(settings["daily_hours"]),
                "llm_provider": LLM_PROVIDER,
                "llm_model": OLLAMA_MODEL,
            },
            "topics": ranked,
            "study_plan": plan,
            "recent_trace": recent_trace,
            "next_recommendation": recommendation,
        }
