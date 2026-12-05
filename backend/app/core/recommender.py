"""Course-agnostic next-topic and next-action recommender."""

from __future__ import annotations

from typing import Any


def build_recommendation(ranked_topics: list[dict[str, Any]]) -> dict[str, Any]:
    """Recommend the highest-leverage next topic and concrete study action."""
    if not ranked_topics:
        return {
            "topic_id": None,
            "topic_title": None,
            "recommended_action": "No topics found for this course.",
            "reasons": [],
            "suggested_quiz_topic": None,
        }

    top = ranked_topics[0]
    topic_by_id = {t["topic_id"]: t for t in ranked_topics}
    breakdown = top["priority_breakdown"]

    # Check if a prerequisite of the top topic is itself weak (< 0.65)
    prereq_warning = None
    for pid in top.get("prerequisites", []):
        prereq = topic_by_id.get(pid)
        if prereq and float(prereq["mastery_score"]) < 0.65:
            prereq_warning = prereq
            break

    target = prereq_warning or top
    weak_subs = target.get("weak_subtopics", [])
    mastery_pct = round(float(target["mastery_score"]) * 100)
    weight_pct = round(float(target["exam_weight"]) * 100)

    reasons: list[str] = [
        f"Current mastery is {mastery_pct}% ({target['readiness_label']}).",
        f"Carries {weight_pct}% exam weight with priority score {target['priority_score']:.2f}.",
    ]
    if breakdown["downstream_impacted"]:
        impacted_titles = [
            topic_by_id[d]["title"] for d in breakdown["downstream_impacted"] if d in topic_by_id
        ]
        if impacted_titles:
            reasons.append(
                "Prerequisite bottleneck affecting downstream topic(s): "
                + ", ".join(impacted_titles)
                + "."
            )
    if weak_subs:
        reasons.append("Flagged weak sub-concepts: " + ", ".join(weak_subs[:3]) + ".")

    if float(target["mastery_score"]) < 0.60:
        focus = weak_subs[0] if weak_subs else target["title"]
        action = (
            f"Review '{focus}' in {target['title']}, then take a 3-question diagnostic micro-quiz."
        )
    else:
        action = f"Take a 3-question check on {target['title']} to lock in exam readiness."

    return {
        "topic_id": target["topic_id"],
        "topic_title": target["title"],
        "priority_score": target["priority_score"],
        "recommended_action": action,
        "reasons": reasons,
        "suggested_quiz_topic": target["topic_id"],
        "weak_subtopics": weak_subs,
    }
