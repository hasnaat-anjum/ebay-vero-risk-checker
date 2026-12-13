"""Risk score bands and grade names.

Score bands (points are added per finding, capped at 100):
    0-9    Safe         -- no meaningful VeRO signals found
    10-39  Caution      -- fix the findings, then re-scan before listing
    40-69  High risk    -- likely takedown territory; do not list as-is
    70-100 Do not list  -- counterfeit/unauthorised signals; do not list
"""

from __future__ import annotations

GRADES = ("Safe", "Caution", "High risk", "Do not list")


def grade_for_score(score: int) -> str:
    if score < 10:
        return "Safe"
    if score < 40:
        return "Caution"
    if score < 70:
        return "High risk"
    return "Do not list"


def clamp_score(points: int) -> int:
    return max(0, min(100, points))


def summarise(results) -> dict:
    """Counts by grade plus total/average/max score for a batch of results."""
    counts = {grade: 0 for grade in GRADES}
    scores = []
    for result in results:
        counts[result.grade] = counts.get(result.grade, 0) + 1
        scores.append(result.score)
    return {
        "total": len(scores),
        "by_grade": counts,
        "average_score": round(sum(scores) / len(scores), 1) if scores else 0.0,
        "max_score": max(scores) if scores else 0,
        "high_risk_or_worse": counts["High risk"] + counts["Do not list"],
    }
