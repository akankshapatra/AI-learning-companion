"""Unit tests for deterministic priority, mastery, planner, recommender, and SQLite store."""

from __future__ import annotations

import pytest

from backend.app.core.mastery import update_mastery
from backend.app.core.planner import generate_study_plan
from backend.app.core.priority import compute_priorities
from backend.app.core.recommender import build_recommendation
from backend.app.db import StateStore


def _sample_topics() -> list[dict]:
    return [
        {
            "topic_id": "t_base",
            "title": "Base Topic",
            "module": "M1",
            "exam_weight": 0.15,
            "prerequisites": [],
            "mastery_score": 0.72,
            "previous_mastery": 0.72,
            "weak_subtopics": [],
        },
        {
            "topic_id": "t_mid",
            "title": "Mid Topic",
            "module": "M2",
            "exam_weight": 0.25,
            "prerequisites": ["t_base"],
            "mastery_score": 0.42,
            "previous_mastery": 0.42,
            "weak_subtopics": ["partial dependency"],
        },
        {
            "topic_id": "t_adv",
            "title": "Advanced Topic",
            "module": "M3",
            "exam_weight": 0.25,
            "prerequisites": ["t_mid"],
            "mastery_score": 0.64,
            "previous_mastery": 0.64,
            "weak_subtopics": [],
        },
        {
            "topic_id": "t_leaf",
            "title": "Leaf Topic",
            "module": "M4",
            "exam_weight": 0.15,
            "prerequisites": [],
            "mastery_score": 0.72,
            "previous_mastery": 0.72,
            "weak_subtopics": [],
        },
    ]


def test_priority_score_formula_and_prereq_boost():
    ranked = compute_priorities(_sample_topics(), days_until_exam=5)
    by_id = {t["topic_id"]: t for t in ranked}

    # Weakest high-weight topic ranks first
    assert ranked[0]["topic_id"] == "t_mid"
    assert 0.0 <= ranked[0]["priority_score"] <= 1.0

    # t_base and t_leaf have identical mastery & weight, but t_base has prerequisites downstream
    assert by_id["t_base"]["priority_breakdown"]["prereq_boost"] > 0.0
    assert by_id["t_leaf"]["priority_breakdown"]["prereq_boost"] == 0.0
    assert by_id["t_base"]["priority_score"] > by_id["t_leaf"]["priority_score"]


def test_urgency_increases_as_exam_days_decrease():
    topics = _sample_topics()
    ranked_10d = {t["topic_id"]: t for t in compute_priorities(topics, days_until_exam=10)}
    ranked_2d = {t["topic_id"]: t for t in compute_priorities(topics, days_until_exam=2)}

    assert ranked_2d["t_mid"]["priority_breakdown"]["urgency"] > ranked_10d["t_mid"]["priority_breakdown"]["urgency"]
    assert ranked_2d["t_mid"]["priority_score"] > ranked_10d["t_mid"]["priority_score"]


def test_mastery_update_formula_and_subtopics():
    # Perfect score: delta = (1.0 - 0.5) * 0.35 = +0.175
    new_m, delta, weak, newly_flagged = update_mastery(
        current_mastery=0.42,
        score_ratio=1.0,
        existing_weak_subtopics=["partial dependency", "3NF lossless join"],
        missed_subtopics=[],
        passed_subtopics=["partial dependency"],
    )
    assert new_m == pytest.approx(0.595, abs=1e-4)
    assert delta == pytest.approx(0.175, abs=1e-4)
    assert "partial dependency" not in weak
    assert "3NF lossless join" in weak
    assert newly_flagged == []

    # Failing score: delta = (0.0 - 0.5) * 0.35 = -0.175, clamped at 0.05
    low_m, low_delta, weak2, newly_flagged2 = update_mastery(
        current_mastery=0.10,
        score_ratio=0.0,
        existing_weak_subtopics=[],
        missed_subtopics=["BCNF decomposition"],
    )
    assert low_m == 0.05
    assert low_delta == pytest.approx(-0.05, abs=1e-4)
    assert weak2 == ["BCNF decomposition"]
    assert newly_flagged2 == ["BCNF decomposition"]


def test_study_plan_allocation_exact_minutes_and_diff():
    ranked = compute_priorities(_sample_topics(), days_until_exam=5)
    plan1 = generate_study_plan("generic_course", ranked, days_until_exam=5, daily_hours=2.0)

    assert plan1["total_minutes"] == 600
    assert len(plan1["days"]) == 5
    assert sum(d["total_minutes"] for d in plan1["days"]) == 600
    assert sum(plan1["topic_minutes"].values()) == 600
    # Top priority topic gets the largest share
    assert plan1["topic_minutes"]["t_mid"] >= plan1["topic_minutes"]["t_leaf"]

    # After updating settings, diff summary reflects budget change
    plan2 = generate_study_plan(
        "generic_course",
        ranked,
        days_until_exam=3,
        daily_hours=2.5,
        previous_plan=plan1,
        trigger_reason="Exam horizon updated.",
    )
    assert plan2["total_minutes"] == 450
    assert len(plan2["days"]) == 3
    assert "600m to 450m" in plan2["what_changed"]


def test_recommender_highlights_prereq_and_weak_subtopics():
    ranked = compute_priorities(_sample_topics(), days_until_exam=5)
    rec = build_recommendation(ranked)
    assert rec["topic_id"] == "t_mid"
    assert "partial dependency" in " ".join(rec["reasons"])


def test_sqlite_state_store_seed_and_reset(tmp_path):
    store = StateStore(db_path=tmp_path / "test.db")
    state = store.get_state("dbms")

    assert state["course_id"] == "dbms"
    assert len(state["topics"]) == 5
    assert state["settings"]["days_until_exam"] == 5
    assert state["settings"]["daily_hours"] == 2.0
    assert state["topics"][0]["topic_id"] == "normalization"

    updated = store.update_settings("dbms", days_until_exam=3, daily_hours=3.0)
    assert updated["settings"]["days_until_exam"] == 3
    assert updated["study_plan"]["total_minutes"] == 540

    reset = store.reset_course_demo("dbms")
    assert reset["settings"]["days_until_exam"] == 5
    assert reset["topics"][0]["mastery_score"] == 0.42
