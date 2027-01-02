from datetime import timedelta

import pytest
from sqlalchemy import select

from app import clock
from app.models import Feedback, LessonConclusion, Notification
from app.services import automation, lesson_logic


@pytest.mark.parametrize("acknowledge_before_final", [True, False])
def test_acknowledgement_reminders(db, world, acknowledge_before_final):
    lesson = world.lesson(days_ahead=-10, approve=False)
    lesson.status = "closed"
    sent_at = clock.now()
    lesson.conclusion = LessonConclusion(summary="Conclusion", sent_at=sent_at)
    review = Feedback(lesson_id=lesson.id, author_id=world.obs1.id, status="submitted",
                      due_at=sent_at, submitted_at=sent_at, check_status="accepted")
    db.add(review)
    db.commit()

    def cycle_at(elapsed):
        report = automation.run_cycle(db, now=sent_at + elapsed)
        assert not report.get("errors")
        return report.get("ack_reminders", [])

    def recipients(kind):
        return sorted(db.scalars(select(Notification.user_id).where(
            Notification.lesson_id == lesson.id, Notification.kind == kind
        )))

    first, final = timedelta(days=3), timedelta(days=7)
    assert cycle_at(first - timedelta(seconds=1)) == []
    assert recipients("ack_reminder") == []
    assert cycle_at(first) == [lesson.id]
    assert cycle_at(first) == []
    assert recipients("ack_reminder") == [world.teacher.id]
    assert recipients("ack_missing") == []

    lesson_logic.acknowledge_review(db, review, world.teacher)
    if acknowledge_before_final:
        lesson_logic.acknowledge_conclusion(db, lesson, world.teacher)

    assert cycle_at(final - timedelta(seconds=1)) == []
    assert cycle_at(final) == ([] if acknowledge_before_final else [lesson.id])
    assert cycle_at(final + timedelta(days=1)) == []
    expected_count = 1 if acknowledge_before_final else 2
    assert recipients("ack_reminder") == [world.teacher.id] * expected_count
    expected_managers = [] if acknowledge_before_final else sorted([world.methodist.id, world.admin.id])
    assert recipients("ack_missing") == expected_managers
    assert lesson.conclusion.ack_reminders == expected_count
