"""Deterministic prerequisite-aware topic priority scoring."""

from __future__ import annotations

from collections import deque
from typing import Any


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp a floating-point value to [low, high]."""
    return max(low, min(high, value))


def readiness_label(mastery_score: float) -> str:
    """Return human-readable readiness tier for a mastery score."""
    if mastery_score < 0.50:
        return "At Risk"
    if mastery_score < 0.72:
        return "Developing"
    if mastery_score < 0.85:
        return "Proficient"
    return "Exam-Ready"


def _downstream_dependents(
    topic_id: str,
    dependents_map: dict[str, list[str]],
) -> dict[str, int]:
    """Return map of downstream topic_id -> shortest hop distance from topic_id."""
    distances: dict[str, int] = {}
    queue: deque[tuple[str, int]] = deque((child, 1) for child in dependents_map.get(topic_id, []))
    while queue:
        curr, dist = queue.popleft()
        if curr == topic_id or curr in distances:
            continue
        distances[curr] = dist
        for nxt in dependents_map.get(curr, []):
            if nxt not in distances and nxt != topic_id:
                queue.append((nxt, dist + 1))
    return distances


def compute_priorities(
    topics: list[dict[str, Any]],
    days_until_exam: int,
) -> list[dict[str, Any]]:
    """Compute transparent priority scores and rankings for all topics in a course.

    Formula:
        weakness = 1.0 - mastery_score
        urgency = clamp(weakness * clamp(5.0 / (days_until_exam + 3.0), 0.2, 1.0), 0, 1)
        prereq_boost = clamp(sum((1 - d.mastery) * d.exam_weight * hop_decay) * 3.0, 0, 1)
        priority_score = clamp(
            0.40 * weakness + 0.25 * exam_weight + 0.20 * urgency + 0.15 * prereq_boost,
            0.0,
            1.0,
        )
    """
    topic_map = {t["topic_id"]: t for t in topics}
    dependents_map: dict[str, list[str]] = {t["topic_id"]: [] for t in topics}
    for t in topics:
        for prereq_id in t.get("prerequisites", []):
            if prereq_id in dependents_map:
                dependents_map[prereq_id].append(t["topic_id"])

    time_pressure = clamp(5.0 / (max(days_until_exam, 1) + 3.0), 0.20, 1.0)
    enriched: list[dict[str, Any]] = []

    for t in topics:
        tid = t["topic_id"]
        mastery = float(t["mastery_score"])
        prev_mastery = float(t.get("previous_mastery", mastery))
        exam_weight = float(t["exam_weight"])
        weakness = clamp(1.0 - mastery, 0.0, 1.0)
        urgency = clamp(weakness * time_pressure, 0.0, 1.0)

        downstream = _downstream_dependents(tid, dependents_map)
        boost_raw = 0.0
        impacted_ids: list[str] = []
        for dep_id, hop in downstream.items():
            dep = topic_map[dep_id]
            dep_weakness = clamp(1.0 - float(dep["mastery_score"]), 0.0, 1.0)
            hop_decay = 1.0 if hop == 1 else 0.5 ** (hop - 1)
            contrib = dep_weakness * float(dep["exam_weight"]) * hop_decay
            boost_raw += contrib
            if dep_weakness > 0.15:
                impacted_ids.append(dep_id)

        prereq_boost = clamp(boost_raw * 3.0, 0.0, 1.0)
        priority_score = clamp(
            0.40 * weakness
            + 0.25 * exam_weight
            + 0.20 * urgency
            + 0.15 * prereq_boost,
            0.0,
            1.0,
        )

        enriched.append(
            {
                **t,
                "mastery_score": round(mastery, 4),
                "previous_mastery": round(prev_mastery, 4),
                "mastery_delta": round(mastery - prev_mastery, 4),
                "priority_score": round(priority_score, 4),
                "readiness_label": readiness_label(mastery),
                "priority_breakdown": {
                    "weakness": round(weakness, 4),
                    "exam_weight": round(exam_weight, 4),
                    "urgency": round(urgency, 4),
                    "prereq_boost": round(prereq_boost, 4),
                    "downstream_impacted": impacted_ids,
                },
            }
        )

    enriched.sort(
        key=lambda item: (-item["priority_score"], -item["exam_weight"], item["topic_id"])
    )
    for idx, item in enumerate(enriched, start=1):
        item["priority_rank"] = idx

    return enriched
