"""Who may do what: every row is an action, the roles that may do it, and a request made on behalf of every role."""

from datetime import timedelta
from itertools import count

import pytest
from conftest import World, docx_bytes, travel_to

from app import clock
from app.models import AIAnalysis
from app.services import app_settings, lesson_logic

ADMIN = {"admin"}
MANAGERS = {"admin", "methodist"}
ANALYTICS = {"admin", "methodist", "dean", "leadership"}
ROLES = ("admin", "methodist", "teacher", "colleague", "dean", "leadership")

_numbers = count(1)


def person(world: World, role: str):
    return world.obs1 if role == "colleague" else getattr(world, role)


def add_lesson(client, world, headers):
    return client.post("/api/lessons", headers=headers, json={
        "trimester_id": world.trimester.id,
        "teacher_id": world.teacher.id,
        "topic": "Работа с данными",
        "discipline": "Базы данных",
        # another day every time, otherwise the teacher and the room are busy
        "date": str(clock.now().date() + timedelta(days=20 + next(_numbers))),
        "start_time": "10:00",
        "end_time": "10:50",
        "location_text": "C1.2.243K",
    })


def add_year(client, world, headers):
    start = 2030 + next(_numbers)
    return client.post("/api/years", headers=headers, json={"name": f"{start}-{start + 1}"})


def approve_schedule(client, world, headers):
    world.lesson(days_ahead=14 + next(_numbers), approve=False)
    world.db.refresh(world.trimester)  # the previous role may have approved it
    world.trimester.status = "draft"
    world.db.commit()
    return client.post(f"/api/trimesters/{world.trimester.id}/approve", headers=headers)


def reschedule(client, world, headers):
    lesson = world.lesson(days_ahead=14)
    return client.post(f"/api/lessons/{lesson.id}/reschedule", headers=headers, json={
        "date": str(lesson.date + timedelta(days=200 + next(_numbers))),
        "start_time": "12:00",
        "end_time": "12:50",
        "location_text": "C1.2.243K",
        "reason": "Болезнь преподавателя",
    })


def annul(client, world, headers):
    lesson = world.lesson(days_ahead=14)
    return client.post(f"/api/lessons/{lesson.id}/annul", headers=headers, json={"reason": "Нет материалов"})


def extend(client, world, headers):
    lesson = world.lesson(days_ahead=14)
    until = lesson.materials_deadline + timedelta(days=2)
    return client.post(f"/api/lessons/{lesson.id}/extend", headers=headers, json={"reason": "По просьбе", "until": until.isoformat()})


def upload_plan(client, world, headers):
    lesson = world.lesson(days_ahead=14)
    return client.post(f"/api/lessons/{lesson.id}/materials/plan", headers=headers,
                       files={"file": ("План.docx", docx_bytes(), "application/octet-stream")})


def add_attendees(client, world, headers):
    lesson = world.lesson(days_ahead=14)
    lesson.status = "completed"
    world.db.commit()
    travel_to(lesson.end_dt + timedelta(hours=1))
    r = client.post(f"/api/lessons/{lesson.id}/attendance", headers=headers, json={"user_ids": [world.obs2.id]})
    clock.set_offset(0)
    return r


def request(method: str, url: str, **kw):
    return lambda client, world, headers: client.request(method, url, headers=headers, **kw)


ACTIONS = {
    "add a lesson by hand": (ADMIN, add_lesson),
    "create an academic year": (ADMIN, add_year),
    "download the schedule template": (MANAGERS, request("GET", "/api/schedule/template")),
    "approve the schedule": (MANAGERS, approve_schedule),
    "move a lesson": (MANAGERS, reschedule),
    "annul a lesson": (MANAGERS, annul),
    "extend the deadline": (MANAGERS, extend),
    "upload the materials": ({"admin", "teacher"}, upload_plan),
    "enter the attendance sheet": (MANAGERS, add_attendees),
    "see who has not filled in the form": (MANAGERS, request("GET", "/api/feedback-control")),
    "change the deadlines": (MANAGERS, request("PUT", "/api/settings", json={"deadline_days": 5, "ack_reminder_days": [2, 5]})),
    "change the poster theme": (MANAGERS, request("PUT", "/api/settings", json={"poster_theme": "winter"})),
    "change the annulment policy": (ADMIN, request("PUT", "/api/settings", json={"annul_policy": "grace"})),
    "run the automation": (ADMIN, request("POST", "/api/automation/run")),
    "read the e-mail log": (ADMIN, request("GET", "/api/emails")),
    "add a feedback criterion": (ADMIN, request("POST", "/api/feedback/criteria", json={"title": "Обратная связь"})),
    "download the staff template": (ADMIN, request("GET", "/api/users/import/template")),
    "open the analytics": (ANALYTICS, request("GET", "/api/analytics")),
}


@pytest.mark.parametrize("action", ACTIONS)
def test_only_the_listed_roles_may(action, client, world):
    allowed, act = ACTIONS[action]
    for role in ROLES:
        r = act(client, world, World.auth(person(world, role)))
        if role in allowed:
            assert r.status_code in (200, 201), f"{role}: {r.status_code} {r.text[:300]}"
        else:
            assert r.status_code == 403, f"{role}: {r.status_code} {r.text[:300]}"


def test_two_roles_add_up(client, world, db):
    """A methodist who also teaches uploads the materials of their own lesson, and only of their own."""
    lesson = world.lesson(days_ahead=14)
    files = {"file": ("План.docx", docx_bytes(), "application/octet-stream")}
    headers = World.auth(world.methodist)
    assert client.post(f"/api/lessons/{lesson.id}/materials/plan", headers=headers, files=files).status_code == 403
    assert client.get(f"/api/lessons/{lesson.id}", headers=headers).json()["permissions"]["upload"] is False

    world.methodist.roles = ["methodist", "teacher"]
    lesson.teacher_id = world.methodist.id
    db.commit()
    assert client.post(f"/api/lessons/{lesson.id}/materials/plan", headers=headers, files=files).status_code == 200
    assert client.get(f"/api/lessons/{lesson.id}", headers=headers).json()["permissions"]["upload"] is True


def test_a_foreign_key_changes_nothing(client, world, db):
    """One setting of the administrator in the request, and the deadlines from the same request are not saved either."""
    r = client.put("/api/settings", headers=World.auth(world.methodist), json={"deadline_days": 3, "mailing_enabled": False})
    assert r.status_code == 403
    assert app_settings.get(db, "deadline_days") == 7
    assert app_settings.get(db, "mailing_enabled") is True


@pytest.mark.parametrize("bad", [
    {"poster_theme": "halloween"},
    {"ack_reminder_days": []},
    {"ack_reminder_days": [7, 3]},
    {"feedback_reminder_days": [0]},
    {"feedback_reminder_days": "1, 2"},
])
def test_wrong_values_are_rejected(bad, client, world):
    assert client.put("/api/settings", headers=World.auth(world.methodist), json=bad).status_code == 400


def test_the_ai_summary_is_for_the_staff_only(client, world, db):
    lesson = world.lesson(days_ahead=14)
    travel_to(lesson.end_dt + timedelta(minutes=5))
    lesson.status = "completed"
    lesson_logic.register_attendance(db, lesson, world.obs1, source="manual", actor=world.admin, confirmed=True)
    lesson_logic.confirm_attendance(db, lesson, world.admin, None)
    db.add(AIAnalysis(lesson_id=lesson.id, kind="feedback", provider="local", result={
        "summary": "Занятие прошло хорошо", "sentiment": "positive", "strengths": [], "improvements": [], "recommendations": [],
    }))
    db.commit()

    for role in ("admin", "methodist", "dean", "leadership", "teacher"):
        headers = World.auth(person(world, role))
        reviews = client.get(f"/api/lessons/{lesson.id}/feedback", headers=headers)
        card = client.get(f"/api/lessons/{lesson.id}", headers=headers)
        assert reviews.status_code == card.status_code == 200
        if role == "teacher":
            assert reviews.json()["ai_summary"] is None
            assert "feedback" not in card.json()["analyses"]
        else:
            assert reviews.json()["ai_summary"]["result"]["summary"] == "Занятие прошло хорошо"
            assert card.json()["analyses"]["feedback"] is not None
    assert client.post(f"/api/lessons/{lesson.id}/ai/feedback", headers=World.auth(world.teacher)).status_code == 403
