"""Deterministic mastery update and weak sub-concept tagging."""

from __future__ import annotations

from typing import Iterable

from .priority import clamp


def update_mastery(
    current_mastery: float,
    score_ratio: float,
    existing_weak_subtopics: list[str],
    missed_subtopics: Iterable[str],
    passed_subtopics: Iterable[str] = (),
) -> tuple[float, float, list[str], list[str]]:
    """Apply deterministic mastery delta and update weak subtopics.

    Formula:
        delta = (score_ratio - 0.5) * 0.35
        new_mastery = clamp(current_mastery + delta, 0.05, 0.99)

    Returns:
        (new_mastery, applied_delta, updated_weak_subtopics, newly_flagged_subtopics)
    """
    ratio = clamp(float(score_ratio), 0.0, 1.0)
    raw_delta = (ratio - 0.5) * 0.35
    new_mastery = round(clamp(float(current_mastery) + raw_delta, 0.05, 0.99), 4)
    applied_delta = round(new_mastery - float(current_mastery), 4)

    missed_list = [s.strip() for s in missed_subtopics if s and s.strip()]
    missed_lower = {s.lower() for s in missed_list}
    passed_lower = {s.strip().lower() for s in passed_subtopics if s and s.strip()}

    updated: list[str] = []
    seen: set[str] = set()
    for sub in existing_weak_subtopics:
        key = sub.strip().lower()
        if not key or key in seen:
            continue
        # Clear a previously flagged weak subtopic if it was tested and passed cleanly
        if key in passed_lower and key not in missed_lower:
            continue
        updated.append(sub.strip())
        seen.add(key)

    newly_flagged: list[str] = []
    for sub in missed_list:
        key = sub.lower()
        if key not in seen:
            updated.append(sub)
            seen.add(key)
            newly_flagged.append(sub)

    return new_mastery, applied_delta, updated, newly_flagged
