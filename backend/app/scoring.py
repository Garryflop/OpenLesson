"""One rule for every average score in OpenLesson.

A review's average is the mean of its 1–5 scores. A lesson's average is the mean of its submitted
reviews' averages, so every colleague who reviewed the lesson counts once. Both are computed from the
raw scores and rounded to two decimals only once, where the number leaves the backend. Rounding the
intermediate values made the lesson card and the feedback summary disagree by 0.01 (4.68 vs 4.67).
"""

from collections.abc import Iterable
from statistics import fmean
from typing import Protocol


class _Scored(Protocol):
    scores: dict | None


def review_mean(scores: dict | None) -> float | None:
    vals = [int(v) for v in (scores or {}).values() if v]
    return fmean(vals) if vals else None


def lesson_mean(submitted: Iterable[_Scored]) -> float | None:
    """Average of a lesson: pass the submitted reviews only."""
    vals = [m for f in submitted if (m := review_mean(f.scores)) is not None]
    return fmean(vals) if vals else None


def rounded(value: float | None) -> float | None:
    return None if value is None else round(value, 2)
