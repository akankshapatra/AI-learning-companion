"""Deterministic multi-day study plan generator and plan diff summarizer."""

from __future__ import annotations

from typing import Any, Optional


def _allocate_topic_minutes(
    ranked_topics: list[dict[str, Any]],
    total_minutes: int,
) -> dict[str, int]:
    """Allocate total_minutes across topics in 5-minute increments weighted by priority."""
    if not ranked_topics or total_minutes <= 0:
        return {t["topic_id"]: 0 for t in ranked_topics}

    # Square-ish emphasis on higher priority while ensuring every topic gets consideration
    weights = [max(float(t["priority_score"]), 0.05) ** 1.35 for t in ranked_topics]
    weight_sum = sum(weights) or 1.0

    unit = 5
    total_units = max(1, total_minutes // unit)
    raw_units = [total_units * (w / weight_sum) for w in weights]
    floored = [int(u) for u in raw_units]
    remainder = total_units - sum(floored)

    # Distribute remainder units by largest fractional part
    fractions = sorted(
        range(len(ranked_topics)),
        key=lambda i: (raw_units[i] - floored[i], ranked_topics[i]["priority_score"]),
        reverse=True,
    )
    for idx in fractions[:remainder]:
        floored[idx] += 1

    allocations: dict[str, int] = {}
    allocated_sum = 0
    for i, topic in enumerate(ranked_topics):
        mins = floored[i] * unit
        allocations[topic["topic_id"]] = mins
        allocated_sum += mins

    # Adjust any sub-5-minute remainder onto the highest-priority topic
    diff = total_minutes - allocated_sum
    if diff != 0:
        top_id = ranked_topics[0]["topic_id"]
        allocations[top_id] = max(0, allocations[top_id] + diff)

    return allocations


def _block_type_for_topic(topic: dict[str, Any], has_review_yet: bool) -> str:
    mastery = float(topic["mastery_score"])
    if mastery < 0.65:
        return "Concept Review" if not has_review_yet else "Micro-Quiz Check"
    if mastery < 0.80:
        return "Targeted Practice" if not has_review_yet else "Micro-Quiz Check"
    return "Micro-Quiz Check"


def summarize_plan_change(
    previous_plan: Optional[dict[str, Any]],
    new_plan: dict[str, Any],
    trigger_reason: Optional[str] = None,
) -> str:
    """Produce a concise, human-readable summary of what changed in the study plan."""
    if not previous_plan:
        top_topic = (
            new_plan["days"][0]["blocks"][0]["topic_title"]
            if new_plan["days"] and new_plan["days"][0]["blocks"]
            else "top-priority topics"
        )
        return (
            f"Initial {new_plan['days_until_exam']}-day triage plan built "
            f"({new_plan['total_minutes']} min total). Day 1 starts with {top_topic}."
        )

    prev_mins: dict[str, int] = previous_plan.get("topic_minutes", {})
    new_mins: dict[str, int] = new_plan.get("topic_minutes", {})

    deltas: list[tuple[str, int, int, int]] = []
    for tid, new_val in new_mins.items():
        old_val = int(prev_mins.get(tid, 0))
        if new_val != old_val:
            deltas.append((tid, old_val, new_val, new_val - old_val))

    parts: list[str] = []
    if trigger_reason:
        parts.append(trigger_reason)

    prev_total = int(previous_plan.get("total_minutes", 0))
    if new_plan["total_minutes"] != prev_total:
        parts.append(
            f"Budget updated from {prev_total}m to {new_plan['total_minutes']}m "
            f"({new_plan['days_until_exam']}d × {new_plan['daily_hours']}h/day)."
        )

    if deltas:
        deltas.sort(key=lambda x: abs(x[3]), reverse=True)
        top_changes = []
        for tid, old_val, new_val, diff in deltas[:2]:
            sign = "+" if diff > 0 else ""
            top_changes.append(f"{tid}: {old_val}m → {new_val}m ({sign}{diff}m)")
        parts.append("Rebalanced allocations: " + "; ".join(top_changes) + ".")
    elif not parts:
        parts.append("Schedule verified; current priority order remains optimal.")

    if new_plan["days"] and new_plan["days"][0]["blocks"]:
        first_block = new_plan["days"][0]["blocks"][0]
        parts.append(
            f"Day 1 lead block: {first_block['topic_title']} ({first_block['block_type']}, {first_block['minutes']}m)."
        )

    return " ".join(parts)


def generate_study_plan(
    course_id: str,
    ranked_topics: list[dict[str, Any]],
    days_until_exam: int,
    daily_hours: float,
    previous_plan: Optional[dict[str, Any]] = None,
    trigger_reason: Optional[str] = None,
) -> dict[str, Any]:
    """Generate a deterministic day-by-day study plan sorted by priority_score."""
    days_count = max(1, int(days_until_exam))
    hours = max(0.5, float(daily_hours))
    total_minutes = int(round(days_count * hours * 60))

    ordered = sorted(
        ranked_topics,
        key=lambda t: (-float(t["priority_score"]), -float(t["exam_weight"]), t["topic_id"]),
    )
    topic_minutes = _allocate_topic_minutes(ordered, total_minutes)

    # Create a queue of topic work chunks (paired review + short practice for weak topics)
    work_chunks: list[dict[str, Any]] = []
    for topic in ordered:
        tid = topic["topic_id"]
        mins = topic_minutes.get(tid, 0)
        if mins <= 0:
            continue

        weak_subtopics = list(topic.get("weak_subtopics", []))
        mastery = float(topic["mastery_score"])

        if mastery < 0.70 and mins >= 45:
            # Pair a Concept Review block with a short Micro-Quiz Check block
            practice_mins = max(15, min(25, (mins // 3 // 5) * 5 or 15))
            review_mins = mins - practice_mins
            work_chunks.append(
                {
                    "topic_id": tid,
                    "topic_title": topic["title"],
                    "minutes": review_mins,
                    "block_type": "Concept Review",
                    "priority_score": float(topic["priority_score"]),
                    "focus_subtopics": weak_subtopics[:3],
                }
            )
            work_chunks.append(
                {
                    "topic_id": tid,
                    "topic_title": topic["title"],
                    "minutes": practice_mins,
                    "block_type": "Micro-Quiz Check",
                    "priority_score": float(topic["priority_score"]),
                    "focus_subtopics": weak_subtopics[:2],
                }
            )
        else:
            work_chunks.append(
                {
                    "topic_id": tid,
                    "topic_title": topic["title"],
                    "minutes": mins,
                    "block_type": _block_type_for_topic(topic, has_review_yet=False),
                    "priority_score": float(topic["priority_score"]),
                    "focus_subtopics": weak_subtopics[:3],
                }
            )

    # Pack work chunks across days_count days greedily
    day_target = total_minutes // days_count
    days: list[dict[str, Any]] = []
    chunk_idx = 0
    remaining_in_chunk = work_chunks[0]["minutes"] if work_chunks else 0

    for day_num in range(1, days_count + 1):
        budget = day_target if day_num < days_count else (total_minutes - day_target * (days_count - 1))
        day_blocks: list[dict[str, Any]] = []
        used = 0

        while budget > 0 and chunk_idx < len(work_chunks):
            chunk = work_chunks[chunk_idx]
            take = min(budget, remaining_in_chunk)
            if take > 0:
                # Merge consecutive identical topic + block_type on the same day if split
                if (
                    day_blocks
                    and day_blocks[-1]["topic_id"] == chunk["topic_id"]
                    and day_blocks[-1]["block_type"] == chunk["block_type"]
                ):
                    day_blocks[-1]["minutes"] += take
                else:
                    day_blocks.append(
                        {
                            "topic_id": chunk["topic_id"],
                            "topic_title": chunk["topic_title"],
                            "minutes": take,
                            "block_type": chunk["block_type"],
                            "priority_score": chunk["priority_score"],
                            "focus_subtopics": chunk["focus_subtopics"],
                        }
                    )
                used += take
                budget -= take
                remaining_in_chunk -= take

            if remaining_in_chunk <= 0:
                chunk_idx += 1
                if chunk_idx < len(work_chunks):
                    remaining_in_chunk = work_chunks[chunk_idx]["minutes"]

        label = "Final Exam Eve Triage" if day_num == days_count and days_count > 1 else (
            "Today — Immediate Focus" if day_num == 1 else f"Day {day_num}"
        )
        days.append(
            {
                "day": day_num,
                "label": label,
                "total_minutes": used,
                "blocks": day_blocks,
            }
        )

    plan = {
        "course_id": course_id,
        "days_until_exam": days_count,
        "daily_hours": hours,
        "total_minutes": total_minutes,
        "days": days,
        "topic_minutes": topic_minutes,
    }
    plan["what_changed"] = summarize_plan_change(previous_plan, plan, trigger_reason=trigger_reason)
    return plan
