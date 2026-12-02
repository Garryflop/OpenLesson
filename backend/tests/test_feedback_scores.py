from datetime import timedelta

from conftest import World

from app import clock
from app.models import Feedback, User
from app.scoring import lesson_mean, review_mean, rounded
from app.services import ai, analytics

# Six colleagues rate both criteria 3, one rates them 3 and 5. Rounding the criterion averages before
# averaging them gave 3.15 in the feedback summary while the lesson card showed 3.14 (team review, Dec 2026).
SCORES = [(3, 3)] * 6 + [(3, 5)]


def lesson_with_reviews(db, world, scores=SCORES, status="closed"):
    lesson = world.lesson(days_ahead=-3, approve=False)
    lesson.status = status
    c1, c2 = (str(c.id) for c in world.criteria)
    now = clock.now()
    for i, (a, b) in enumerate(scores):
        author = User(email=f"reviewer{i}@astanait.edu.kz", full_name=f"Рецензент {i}", roles=["teacher"],
                      department_id=world.teacher.department_id)
        db.add(author)
        db.flush()
        db.add(Feedback(lesson_id=lesson.id, author_id=author.id, status="submitted", scores={c1: a, c2: b},
                        strengths="Понятная структура", due_at=now, submitted_at=now - timedelta(minutes=i)))
    db.commit()
    db.refresh(lesson)
    return lesson


def test_scoring_rules():
    assert review_mean({"1": 3, "2": 5}) == 4
    assert review_mean({}) is None
    assert rounded(lesson_mean([Feedback(scores={"1": a, "2": b}) for a, b in SCORES])) == 3.14
    assert lesson_mean([]) is None


def test_every_screen_shows_the_same_average(client, db, world):
    lesson = lesson_with_reviews(db, world)
    teacher = World.auth(world.teacher)

    card = client.get(f"/api/lessons/{lesson.id}", headers=teacher).json()
    block = client.get(f"/api/lessons/{lesson.id}/feedback", headers=teacher).json()
    summary = ai.summarize_feedback(db, lesson).result["summary"]
    row = analytics.lesson_metrics(lesson, clock.now())

    assert card["avg_score"] == 3.14
    assert block["stats"]["overall"] == 3.14
    assert "3.14 из 5" in summary
    assert row["avg"] == 3.14


def test_received_feedback_lists_only_my_submitted_reviews(client, db, world):
    lesson = lesson_with_reviews(db, world)
    # a form that is still open is not a received review
    db.add(Feedback(lesson_id=lesson.id, author_id=world.obs1.id, status="pending", scores={}, due_at=clock.now()))
    # a lesson that is not held yet has nothing to show
    world.lesson(days_ahead=14)
    db.commit()

    r = client.get("/api/feedback/received", headers=World.auth(world.teacher))
    assert r.status_code == 200
    [entry] = r.json()
    assert entry["lesson"]["id"] == lesson.id
    assert entry["lesson"]["avg_score"] == 3.14
    assert len(entry["items"]) == len(SCORES)
    assert all(f["status"] == "submitted" and f["author"] for f in entry["items"])
    times = [f["submitted_at"] for f in entry["items"]]
    assert times == sorted(times, reverse=True)

    # another teacher does not get someone else's reviews
    assert client.get("/api/feedback/received", headers=World.auth(world.obs1)).json() == []
