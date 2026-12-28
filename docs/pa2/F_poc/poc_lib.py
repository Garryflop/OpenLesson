"""Shared code of the AI summary proof of concept (PA2, component F).

The experiment calls the production function ``app.services.ai.summarize_feedback``. The prompt,
the JSON schema (``FeedbackSummary``) and the rule-based fallback are therefore the ones of the
OpenLesson AI service, not a copy made for the experiment.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BACKEND = REPO / "backend"

# Kazakh letters that Russian does not use (written as escapes so that Latin "i" cannot slip in)
KK_LETTERS = set("\u04d9\u0493\u049b\u04a3\u04e9\u04b1\u04af\u04bb\u0456\u04d8\u0492\u049a\u04a2\u04e8\u04b0\u04ae\u04ba\u0406")

# Sketch 4: 3 sets x 3 runs x 2 models
PLANNED_OUTPUTS = 18
RATING_CODES = {"0": "supported by the reviews", "1": "invented point", "2": "distorted point"}


def bootstrap() -> Path:
    """Point the backend at a throw-away SQLite database and make the ``app`` package importable.

    Must run before the first ``import app``. Returns the temporary folder.
    """
    tmp = Path(tempfile.mkdtemp(prefix="openlesson_poc_"))
    os.environ.update(
        {
            "DATABASE_URL": f"sqlite:///{(tmp / 'poc.db').as_posix()}",
            "STORAGE_DIR": str(tmp / "storage"),
            "SCHEDULER_ENABLED": "false",
            "AI_ENABLED": "false",
            "EMAIL_BACKEND": "console",
            "DEV_LOGIN_ENABLED": "true",
            "ENVIRONMENT": "test",
        }
    )
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    return tmp


def load_sets(path: Path | None = None) -> list[dict]:
    return json.loads((path or HERE / "data" / "review_sets.json").read_text(encoding="utf-8"))


# ---------- test data -----------------------------------------------------------------------


def seed_lesson(db, review_set: dict):
    """Create one finished open lesson with three submitted reviews. Returns the OpenLesson."""
    from app.defaults import CRITERIA, CRITERIA_KK
    from app.models import (AcademicYear, Department, Feedback, FeedbackCriterion, FeedbackStatus,
                            OpenLesson, School, Trimester, User)

    school = db.query(School).filter_by(name="School of Software Engineering").first()
    if school is None:
        school = School(name="School of Software Engineering")
        db.add(school)
        db.flush()
        db.add(Department(name="Department of Computer Engineering", school_id=school.id))
        year = AcademicYear(name="2026-2027", is_current=True)
        year.trimesters = [Trimester(number=2)]
        db.add(year)
        db.flush()
    dept = db.query(Department).filter_by(school_id=school.id).first()
    trimester = db.query(Trimester).first()

    criteria = []
    if not db.query(FeedbackCriterion).count():
        for order, (ru, ru_desc, en, en_desc) in enumerate(CRITERIA, 1):
            kk, kk_desc = CRITERIA_KK[ru]
            criteria.append(FeedbackCriterion(title=ru, description=ru_desc, title_en=en, description_en=en_desc,
                                              title_kk=kk, description_kk=kk_desc, order=order))
        db.add_all(criteria)
    else:
        criteria = db.query(FeedbackCriterion).order_by(FeedbackCriterion.order).all()

    info = review_set["lesson"]
    suffix = f"{review_set['set_id'].lower()}{db.query(User).count()}"
    teacher = User(email=f"teacher.{suffix}@example.edu", full_name=info["teacher"], position=info["teacher_position"],
                   department_id=dept.id, roles=["teacher"], language=review_set["language"])
    db.add(teacher)
    observers = []
    for i, review in enumerate(review_set["reviews"], 1):
        u = User(email=f"observer{i}.{suffix}@example.edu", full_name=review["author"], position="Lecturer",
                 department_id=dept.id, roles=["teacher"], language=review_set["language"])
        db.add(u)
        observers.append(u)
    db.flush()

    lesson_day = date(2026, 12, 10)
    lesson = OpenLesson(
        trimester_id=trimester.id,
        teacher_id=teacher.id,
        teacher_position=info["teacher_position"],
        department_id=dept.id,
        topic=info["topic"],
        discipline=info["discipline"],
        date=lesson_day,
        start_time=dtime(10, 0),
        end_time=dtime(10, 50),
        location_text=info["location"],
        materials_deadline=datetime.combine(lesson_day - timedelta(days=7), dtime(18, 0)),
        status="feedback",
    )
    db.add(lesson)
    db.flush()
    for user, review in zip(observers, review_set["reviews"]):
        db.add(Feedback(
            lesson_id=lesson.id,
            author_id=user.id,
            status=FeedbackStatus.submitted.value,
            scores={str(c.id): s for c, s in zip(criteria, review["scores"])},
            strengths=review["strengths"],
            improvements=review["improvements"],
            comment=review["comment"],
            due_at=datetime.combine(lesson_day + timedelta(days=3), dtime(23, 59)),
            submitted_at=datetime.combine(lesson_day, dtime(12, 0)),
        ))
    db.commit()
    db.refresh(lesson)
    return lesson


# ---------- one run -------------------------------------------------------------------------


@contextmanager
def capture_usage(log: list):
    """Record the ``usage`` block (token counts) of every chat completion the AI service makes."""
    import httpx

    real = httpx.Client

    def hook(response):
        response.read()
        try:
            log.append(response.json().get("usage") or {})
        except ValueError:
            log.append({})

    def factory(**kw):
        hooks = dict(kw.pop("event_hooks", None) or {})
        hooks["response"] = list(hooks.get("response", [])) + [hook]
        return real(event_hooks=hooks, **kw)

    httpx.Client = factory
    try:
        yield log
    finally:
        httpx.Client = real


# Prompt variant B of the Sketch 4 fail action ("tighten the prompt and repeat the run once").
# It is appended to the production prompt for the experiment only. ai.py is not changed.
STRICT_RULES = (
    "Rules for this summary. Use only facts that the reviews state. Copy the average score exactly as given. "
    "Do not add activities, numbers, problems or praise that no review mentions. Do not turn a strength into "
    "a weakness or the other way round. Keep negations as in the reviews. One point per item. "
    "If you are not sure that a point is in the reviews, leave it out."
)


@contextmanager
def prompt_variant(name: str):
    """'production' leaves the AI service as it is. 'strict' appends STRICT_RULES to every prompt."""
    from app.services import ai

    if name == "production":
        yield
        return
    if name != "strict":
        raise ValueError(f"unknown prompt variant {name}")
    original = ai._answer_language
    ai._answer_language = lambda: f"{STRICT_RULES}\n\n{original()}"
    try:
        yield
    finally:
        ai._answer_language = original


def run_once(db, lesson, review_set: dict, provider: str, model: str, run: int, variant: str = "production") -> dict:
    """Summarise the reviews of ``lesson`` once through the production AI service."""
    from app.config import settings
    from app.services import ai

    settings.ai_enabled = True
    settings.ai_provider = provider  # "local" (Ollama, OpenAI-compatible API) or "openai"
    settings.ai_model = model
    usage: list[dict] = []
    started = time.perf_counter()
    with capture_usage(usage), prompt_variant(variant):
        # the summary is written in the language of its reader (since commit 4f0e7e3 the staff, not the teacher):
        # the experiment asks for the language of the set, so a Kazakh set gets a Kazakh summary
        analysis = ai.summarize_feedback(db, lesson, lang=review_set["language"])
    seconds = time.perf_counter() - started
    result = analysis.result or {}
    names = [r["author"] for r in review_set["reviews"]]
    return {
        "output_id": f"{review_set['set_id']}-{model_key(model)}{'' if variant == 'production' else '-' + variant}-r{run}",
        "set": review_set["set_id"],
        "language": review_set["language"],
        "prompt_variant": variant,
        "requested_provider": provider,
        "requested_model": model,
        "provider_used": analysis.provider,
        "model_used": analysis.model,
        # the LLM path validates the answer against FeedbackSummary, the fallback means it failed
        "valid_json": analysis.provider != "local",
        "error": analysis.error,
        "seconds": round(seconds, 1),
        "http_calls": len(usage),
        "prompt_tokens": sum(int(u.get("prompt_tokens") or 0) for u in usage),
        "completion_tokens": sum(int(u.get("completion_tokens") or 0) for u in usage),
        "checks": contract_checks(result, review_set["language"], names),
        "result": result,
    }


def model_key(model: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", model.lower())


# ---------- automatic checks ----------------------------------------------------------------


def detect_language(text: str) -> str:
    """'kk', 'ru' or 'en' by script: Kazakh letters, other Cyrillic, or Latin."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "unknown"
    cyrillic = [c for c in letters if "\u0400" <= c <= "\u04ff"]
    if len(cyrillic) < 0.5 * len(letters):
        return "en"
    kazakh = sum(c in KK_LETTERS for c in cyrillic)
    return "kk" if kazakh >= 0.01 * len(cyrillic) else "ru"


def statements(result: dict) -> list[tuple[str, int, str]]:
    """Every statement a rater has to check: summary sentences and list items."""
    out = []
    for n, sentence in enumerate(re.split(r"(?<=[.!?])\s+", (result.get("summary") or "").strip()), 1):
        if sentence:
            out.append(("summary", n, sentence))
    for field in ("strengths", "improvements", "recommendations"):
        for n, item in enumerate(result.get(field) or [], 1):
            out.append((field, n, str(item)))
    return out


def contract_checks(result: dict, language: str, author_names: list[str]) -> dict:
    """Checks that need no human: language, list sizes from the schema descriptions, no reviewer names."""
    text = " ".join(t for _, _, t in statements(result))
    counts = {f: len(result.get(f) or []) for f in ("strengths", "improvements", "recommendations")}
    return {
        "language": detect_language(text),
        "language_ok": detect_language(text) == language,
        "counts": counts,
        "counts_ok": 2 <= counts["strengths"] <= 5 and 1 <= counts["improvements"] <= 4
        and 2 <= counts["recommendations"] <= 4,
        "names_absent": not any(part in text for name in author_names for part in name.split()[:1]),
        "statements": len(statements(result)),
    }


# ---------- human rating and verdict --------------------------------------------------------


def write_rating_sheet(records: list[dict], path: Path) -> int:
    """One row per statement. Raters write 0, 1 or 2 (see RATING_CODES) in their own column."""
    rows = 0
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["output_id", "field", "n", "statement", "rater_dana", "rater_amina", "precheck_claude", "note"])
        for r in records:
            if not r["valid_json"]:
                continue
            for field, n, text in statements(r["result"]):
                w.writerow([r["output_id"], field, n, text, "", "", "", ""])
                rows += 1
    return rows


def read_ratings(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def verdict(records: list[dict], ratings: list[dict], planned: int = PLANNED_OUTPUTS) -> dict:
    """Apply the Sketch 4 rule.

    Pass: all planned outputs exist, all match the JSON schema, and no rated statement is an invented
    point (code 1) for any team rater. Any invalid output or invented point is a fail. Otherwise the
    result is incomplete (missing outputs or missing team ratings).
    """
    produced = len(records)
    invalid = [r["output_id"] for r in records if not r["valid_json"]]
    team_raters = [k for k in (ratings[0].keys() if ratings else []) if k.startswith("rater_")]
    invented, distorted, missing = {}, {}, {}
    for rater in team_raters:
        invented[rater] = sum(1 for row in ratings if (row.get(rater) or "").strip() == "1")
        distorted[rater] = sum(1 for row in ratings if (row.get(rater) or "").strip() == "2")
        missing[rater] = sum(1 for row in ratings if not (row.get(rater) or "").strip())
    precheck = {
        "invented": sum(1 for row in ratings if (row.get("precheck_claude") or "").strip() == "1"),
        "distorted": sum(1 for row in ratings if (row.get("precheck_claude") or "").strip() == "2"),
        "rated": sum(1 for row in ratings if (row.get("precheck_claude") or "").strip()),
    }
    # what the rule would say if the pre-check were a team rating (indication only)
    precheck["indicates"] = "fail" if invalid or precheck["invented"] else ("pass" if precheck["rated"] == len(ratings) else "open")
    reasons = []
    if invalid:
        reasons.append(f"{len(invalid)} output(s) do not match the JSON schema")
    if any(invented.values()):
        reasons.append("invented points found by a team rater")
    if reasons:
        status = "fail"
    else:
        if produced < planned:
            reasons.append(f"only {produced} of {planned} planned outputs were produced")
        if not ratings or not team_raters or any(missing.values()):
            reasons.append("the two team ratings are not complete")
        status = "incomplete" if reasons else "pass"
    return {
        "status": status,
        "planned": planned,
        "produced": produced,
        "valid_json": produced - len(invalid),
        "invalid_outputs": invalid,
        "statements": len(ratings),
        "invented_by_rater": invented,
        "distorted_by_rater": distorted,
        "unrated_by_rater": missing,
        "precheck": precheck,
        "reasons": reasons,
    }
