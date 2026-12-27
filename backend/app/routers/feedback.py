"""Модуль 6. Электронная форма обратной связи, просмотр отзывов и ответы преподавателя."""

import logging
from statistics import mean

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.db import SessionLocal, get_db
from app.deps import (
    can_view_as_staff,
    can_view_lesson_details,
    can_view_reviews,
    ensure,
    get_current_user,
    require_admin,
    require_manager,
)
from app.i18n import pick, tr
from app.models import AIAnalysis, Feedback, FeedbackCriterion, FeedbackReply, FeedbackStatus, LessonStatus, OpenLesson, User
from app.schemas import CheckIn, ConclusionIn, CriterionIn, FeedbackIn, ReplyIn
from app.scoring import lesson_mean, rounded
from app.serializers import analysis_out, conclusion_out, feedback_out, lesson_out, user_brief
from app.services import ai, lesson_logic, notify, reports
from app.services.notify import Message

log = logging.getLogger("openlesson.feedback")
router = APIRouter(prefix="/api", tags=["feedback"])
OPEN = lesson_logic.OPEN_FORMS


def criteria_list(db: Session, active_only: bool = True) -> list[FeedbackCriterion]:
    stmt = select(FeedbackCriterion).order_by(FeedbackCriterion.order, FeedbackCriterion.id)
    if active_only:
        stmt = stmt.where(FeedbackCriterion.is_active.is_(True))
    return list(db.scalars(stmt).all())


def criterion_out(c: FeedbackCriterion) -> dict:
    """``title``/``description`` for display in the request language + raw values for the admin editor."""
    return {
        "id": c.id,
        "title": pick(c.title, c.title_en, c.title_kk),
        "description": pick(c.description, c.description_en, c.description_kk),
        "title_ru": c.title,
        "title_en": c.title_en,
        "title_kk": c.title_kk,
        "description_ru": c.description,
        "description_en": c.description_en,
        "description_kk": c.description_kk,
        "order": c.order,
        "is_active": c.is_active,
    }


@router.get("/feedback/criteria")
def get_criteria(all: bool = False, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [criterion_out(c) for c in criteria_list(db, active_only=not all)]


def _criterion_values(data: CriterionIn, only_sent: bool = False) -> dict:
    """Clean input; on update, fields the client did not send (e.g. ``title_en``/``title_kk``) are left untouched."""
    values = data.model_dump(exclude_unset=only_sent)
    for key in ("description", "title_en", "description_en", "title_kk", "description_kk"):
        if key in values:
            values[key] = (values[key] or "").strip() or None  # blank translation → fall back to Russian
    values["title"] = values["title"].strip()
    return values


@router.post("/feedback/criteria", status_code=201)
def add_criterion(data: CriterionIn, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    c = FeedbackCriterion(**_criterion_values(data))
    db.add(c)
    db.commit()
    return criterion_out(c)


@router.put("/feedback/criteria/{criterion_id}")
def update_criterion(criterion_id: int, data: CriterionIn, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    c = db.get(FeedbackCriterion, criterion_id)
    if c is None:
        raise HTTPException(404)
    for k, v in _criterion_values(data, only_sent=True).items():
        setattr(c, k, v)
    db.commit()
    return criterion_out(c)


@router.get("/feedback/my")
def my_feedback(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.scalars(select(Feedback).where(Feedback.author_id == user.id).order_by(Feedback.due_at.desc())).all()
    return [feedback_out(f, include_author=False, with_check=True) | {"lesson": lesson_out(f.lesson, user)} for f in items]


@router.get("/feedback/received")
def received_feedback(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Colleagues' reviews of the open lessons the user has given, one entry per lesson, newest lesson first (spec 8.3).

    A lesson whose reviews are still with the methodologist is listed without them.
    """
    lessons = db.scalars(
        select(OpenLesson)
        .where(OpenLesson.teacher_id == user.id, OpenLesson.status.in_([LessonStatus.feedback.value, LessonStatus.closed.value]))
        .order_by(OpenLesson.date.desc())
    ).all()
    out = []
    for lesson in lessons:
        released = lesson_logic.reviews_released(lesson)
        submitted = sorted(lesson_logic.submitted_reviews(lesson), key=lambda f: f.submitted_at, reverse=True) if released else []
        out.append({
            "lesson": lesson_out(lesson, user),
            "items": [feedback_out(f) for f in submitted],
            "conclusion": conclusion_out(lesson.conclusion) if released else None,
        })
    return out


def _not_sent() -> str:
    return tr("Отзывы проверяет учебно-методический отдел. Они откроются, когда методист их отправит",
              "The methodological department is checking the reviews. They will open once they are sent to you",
              "Пікірлерді оқу-әдістемелік бөлім тексеріп жатыр. Олар әдіскер жібергеннен кейін ашылады")


def _get(db: Session, feedback_id: int) -> Feedback:
    fb = db.get(Feedback, feedback_id)
    if fb is None:
        raise HTTPException(404, tr("Форма не найдена", "Form not found", "Форма табылмады"))
    return fb


@router.get("/feedback/{feedback_id}")
def get_feedback(feedback_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    fb = _get(db, feedback_id)
    is_author = fb.author_id == user.id
    ensure(
        is_author or (fb.status == FeedbackStatus.submitted.value and can_view_reviews(user, fb.lesson)),
        tr("Форма доступна только зарегистрированному посетителю занятия", "The form is available only to a registered attendee of the lesson",
           "Форма тек сабаққа тіркелген қатысушыға қолжетімді"),
    )
    return feedback_out(fb, with_check=is_author or can_view_as_staff(user, fb.lesson)) | {
        "lesson": lesson_out(fb.lesson, user),
        "criteria": [criterion_out(c) for c in criteria_list(db)],
        "is_author": is_author,
        "editable": is_author and fb.status in OPEN and clock.now() < fb.due_at,
    }


def _apply(fb: Feedback, data: FeedbackIn) -> None:
    fb.scores = {k: v for k, v in data.scores.items()}
    fb.strengths, fb.improvements, fb.comment = data.strengths, data.improvements, data.comment


def _editable(fb: Feedback, user: User) -> None:
    ensure(fb.author_id == user.id, tr("Редактировать отзыв может только его автор", "Only the author can edit the review",
                                           "Пікірді тек оның авторы өңдей алады"))
    if fb.status == FeedbackStatus.submitted.value:
        raise HTTPException(409, tr("Отзыв уже отправлен — повторная отправка невозможна",
                                    "The review has already been submitted and cannot be submitted again",
                                    "Пікір жіберіліп қойған — қайта жіберу мүмкін емес"))
    if fb.status == FeedbackStatus.expired.value or clock.now() >= fb.due_at:
        raise HTTPException(400, tr("Срок заполнения формы истёк", "The deadline for filling in the form has passed",
                                    "Форманы толтыру мерзімі өтіп кетті"))


@router.put("/feedback/{feedback_id}")
def save_draft(feedback_id: int, data: FeedbackIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    fb = _get(db, feedback_id)
    _editable(fb, user)
    _apply(fb, data)
    fb.status = FeedbackStatus.draft.value
    db.commit()
    return feedback_out(fb, include_author=False, with_check=True)


def _summary_job(lesson_id: int) -> None:
    with SessionLocal() as db:
        lesson = db.get(OpenLesson, lesson_id)
        if lesson:
            try:
                ai.summarize_feedback(db, lesson)
            except Exception:  # noqa: BLE001
                log.exception("Summary of the reviews failed for lesson %s", lesson_id)


@router.post("/feedback/{feedback_id}/submit")
def submit(
    feedback_id: int, data: FeedbackIn, background: BackgroundTasks,
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    fb = _get(db, feedback_id)
    _editable(fb, user)
    _apply(fb, data)
    missing = [pick(c.title, c.title_en, c.title_kk) for c in criteria_list(db) if not fb.scores.get(str(c.id))]
    if missing:
        raise HTTPException(400, tr("Оцените все критерии: ", "Rate all criteria: ", "Барлық критерийлерді бағалаңыз: ") + ", ".join(missing))
    if not (data.strengths or "").strip() and not (data.improvements or "").strip():
        raise HTTPException(400, tr("Заполните хотя бы одно текстовое поле (сильные стороны или рекомендации)",
                                    "Fill in at least one text field (strengths or recommendations)",
                                    "Кемінде бір мәтіндік өрісті толтырыңыз (күшті жақтары немесе ұсыныстар)"))
    corrected = fb.check_status is not None  # returned by the methodologist and sent again
    fb.status = FeedbackStatus.submitted.value
    fb.submitted_at = clock.now()
    fb.check_status = fb.check_note = fb.checked_at = fb.checked_by_id = None
    lesson = fb.lesson
    author, topic = user.full_name, lesson.topic
    lesson_logic.log_event(
        db, lesson, "feedback_submitted", lambda: tr(
            f"Получен отзыв от {author}", f"Review received from {author}", f"{author} пікір қалдырды"
        ), user
    )
    notify.send_many(
        db,
        notify.managers(db),
        lambda: Message(
            kind="feedback_received",
            category="Feedback",
            title=tr("Автор исправил отзыв, проверьте его", "A review was corrected, please check it", "Автор пікірін түзетті, тексеріңіз")
            if corrected else
            tr("Новый отзыв ждёт проверки", "A new review is waiting for your check", "Жаңа пікір тексеруді күтіп тұр"),
            intro=[tr(f"{author} оставил(а) отзыв об открытом занятии «{topic}». Преподаватель увидит его после вашей проверки.",
                      f"{author} left a review of the open lesson “{topic}”. The teacher will see it after your check.",
                      f"{author} «{topic}» ашық сабағы туралы пікір қалдырды. Оқытушы оны сіз тексергеннен кейін көреді.")],
            link=f"/lessons/{lesson.id}#feedback",
            link_label=tr("Проверить отзыв", "Check the review", "Пікірді тексеру"),
        ),
        lesson,
        email=False,
    )
    # the last expected review: the methodologists do not have to wait for the deadline
    collected = not lesson_logic.open_forms(lesson) and lesson_logic.collect_reviews(db, lesson)
    db.commit()
    if collected:
        background.add_task(_summary_job, lesson.id)
    return feedback_out(fb, include_author=False, with_check=True)


@router.post("/feedback/{feedback_id}/check")
def check_feedback(feedback_id: int, data: CheckIn, db: Session = Depends(get_db), user: User = Depends(require_manager)):
    """The methodologist accepts the review or returns it to the author with a note."""
    fb = _get(db, feedback_id)
    lesson_logic.check_review(db, fb, user, data.decision == "accept", data.note)
    return feedback_out(fb, with_check=True)


def _ensure_teacher(lesson: OpenLesson, user: User) -> None:
    ensure(lesson.teacher_id == user.id, tr("Отметку «Ознакомлен(а)» ставит только преподаватель, проводивший занятие",
                                            "Only the teacher who gave the lesson can mark the reviews as read",
                                            "«Таныстым» белгісін сабақты өткізген оқытушы ғана қояды"))


@router.post("/feedback/{feedback_id}/acknowledge")
def acknowledge_feedback(feedback_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    fb = _get(db, feedback_id)
    _ensure_teacher(fb.lesson, user)
    if fb.status != FeedbackStatus.submitted.value:
        raise HTTPException(400, tr("Отзыв не был отправлен", "The review was not submitted", "Пікір жіберілмеген"))
    lesson_logic.acknowledge_review(db, fb, user)
    return feedback_out(fb)


@router.post("/feedback/{feedback_id}/replies", status_code=201)
def reply(feedback_id: int, data: ReplyIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    fb = _get(db, feedback_id)
    ensure(fb.lesson.teacher_id == user.id, tr("Ответить может только преподаватель, проводивший занятие",
                                                "Only the teacher who gave the lesson can reply",
                                                "Сабақты өткізген оқытушы ғана жауап бере алады"))
    if fb.status != FeedbackStatus.submitted.value:
        raise HTTPException(400, tr("Отзыв ещё не отправлен", "The review has not been submitted yet", "Пікір әлі жіберілмеген"))
    ensure(lesson_logic.reviews_released(fb.lesson), _not_sent())
    text = data.text.strip()
    r = FeedbackReply(feedback_id=fb.id, author_id=user.id, text=text)
    db.add(r)
    teacher, topic = user.full_name, fb.lesson.topic
    notify.send(
        db,
        fb.author,
        lambda: Message(
            kind="feedback_reply",
            category="Feedback",
            title=tr("Ответ на ваш отзыв", "Reply to your review", "Пікіріңізге жауап"),
            intro=[tr(f"{teacher} ответил(а) на ваш отзыв об открытом занятии «{topic}»:",
                      f"{teacher} replied to your review of the open lesson “{topic}”:",
                      f"{teacher} «{topic}» ашық сабағы туралы пікіріңізге жауап берді:"), text],
            link=f"/feedback/{fb.id}",
        ),
        fb.lesson,
        email=False,
    )
    db.commit()
    return {"id": r.id, "text": r.text, "created_at": r.created_at, "author": user_brief(user)}


def lesson_feedback_stats(db: Session, lesson: OpenLesson) -> dict:
    criteria = criteria_list(db, active_only=False)
    submitted = lesson_logic.submitted_reviews(lesson)
    per = []
    for c in criteria:
        vals = [int(f.scores[str(c.id)]) for f in submitted if f.scores.get(str(c.id))]
        if vals or c.is_active:
            per.append({"id": c.id, "title": pick(c.title, c.title_en, c.title_kk), "average": round(mean(vals), 2) if vals else None,
                        "count": len(vals)})
    return {
        "criteria": per,
        "overall": rounded(lesson_mean(submitted)),
        "submitted": len(submitted),
        "total": len(lesson.feedbacks),
        "pending": [user_brief(f.author) | {"status": f.status, "due_at": f.due_at} for f in lesson.feedbacks if f.status != FeedbackStatus.submitted.value],
    }


def _lesson(db: Session, lesson_id: int) -> OpenLesson:
    lesson = db.get(OpenLesson, lesson_id)
    if lesson is None:
        raise HTTPException(404)
    return lesson


def _ai_summary(db: Session, lesson: OpenLesson, user: User) -> AIAnalysis | None:
    """The latest AI summary of the reviews; the teacher of the lesson does not get it."""
    if not can_view_as_staff(user, lesson):
        return None
    return db.scalars(
        select(AIAnalysis)
        .where(AIAnalysis.lesson_id == lesson.id, AIAnalysis.kind == "feedback")
        .order_by(AIAnalysis.created_at.desc())
    ).first()


@router.get("/lessons/{lesson_id}/feedback")
def lesson_feedback(lesson_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lesson = _lesson(db, lesson_id)
    ensure(can_view_lesson_details(user, lesson))
    staff, visible = can_view_as_staff(user, lesson), can_view_reviews(user, lesson)
    released = lesson_logic.reviews_released(lesson)
    submitted = sorted(lesson_logic.submitted_reviews(lesson), key=lambda f: f.submitted_at) if visible else []
    stats = lesson_feedback_stats(db, lesson)
    if not visible:  # the teacher knows how many reviews there are, but not what is in them
        stats["overall"] = None
        stats["criteria"] = [c | {"average": None, "count": 0} for c in stats["criteria"]]
    if not user.is_manager:
        stats["pending"] = []
    return {
        "items": [feedback_out(f, with_check=staff) for f in submitted],
        "stats": stats,
        "ai_summary": analysis_out(_ai_summary(db, lesson, user)),
        "can_reply": lesson.teacher_id == user.id and released,
        "review_state": lesson_logic.review_state(lesson),
        "sent": released,
        "conclusion": conclusion_out(lesson.conclusion) if visible else None,
        # what is left to do before sending, only for those who can send
        "blockers": [{"code": k, "text": v} for k, v in lesson_logic.send_blockers(lesson).items()] if user.is_manager and not released else [],
    }


@router.put("/lessons/{lesson_id}/conclusion")
def put_conclusion(lesson_id: int, data: ConclusionIn, db: Session = Depends(get_db), user: User = Depends(require_manager)):
    return conclusion_out(lesson_logic.save_conclusion(db, _lesson(db, lesson_id), user, **data.model_dump()))


@router.post("/lessons/{lesson_id}/conclusion/send")
def send_conclusion(lesson_id: int, db: Session = Depends(get_db), user: User = Depends(require_manager)):
    """Send the checked reviews and the conclusion to the teacher."""
    return conclusion_out(lesson_logic.send_reviews(db, _lesson(db, lesson_id), user))


@router.post("/lessons/{lesson_id}/conclusion/acknowledge")
def acknowledge_conclusion(lesson_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lesson = _lesson(db, lesson_id)
    _ensure_teacher(lesson, user)
    lesson_logic.acknowledge_conclusion(db, lesson, user)
    return conclusion_out(lesson.conclusion)


@router.get("/acknowledgements")
def acknowledgements(db: Session = Depends(get_db), _: User = Depends(require_manager)):
    """Teachers who have not acknowledged all the reviews sent to them, the oldest first."""
    out = []
    for lesson in lesson_logic.awaiting_acknowledgement(db):
        done, total = lesson_logic.ack_progress(lesson)
        out.append({
            "lesson": {"id": lesson.id, "topic": lesson.topic, "date": lesson.date},
            "teacher": user_brief(lesson.teacher),
            "sent_at": lesson.conclusion.sent_at,
            "acknowledged": done,
            "total": total,
            "reminders": lesson.conclusion.ack_reminders,
        })
    return out


@router.get("/lessons/{lesson_id}/feedback/pdf")
def lesson_feedback_pdf(lesson_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lesson = _lesson(db, lesson_id)
    ensure(can_view_lesson_details(user, lesson))
    ensure(can_view_reviews(user, lesson), _not_sent())
    summary = _ai_summary(db, lesson, user)
    pdf = reports.feedback_pdf(lesson, lesson_feedback_stats(db, lesson), criteria_list(db, active_only=False), summary)
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="feedback_lesson_{lesson.id}.pdf"'},
    )


@router.get("/feedback-control")
def feedback_control(db: Session = Depends(get_db), _: User = Depends(require_manager)):
    """Список неотправленных отзывов (контроль трёхдневного срока)."""
    rows = db.scalars(
        select(Feedback)
        .where(Feedback.status.in_([*OPEN, FeedbackStatus.expired.value]))
        .order_by(Feedback.due_at.desc())
    ).all()
    now = clock.now()
    return [
        {
            "id": f.id,
            "status": f.status,
            "due_at": f.due_at,
            "overdue": f.status == FeedbackStatus.expired.value or now >= f.due_at,
            "reminders_sent": f.reminders_sent,
            "author": user_brief(f.author),
            "lesson": {"id": f.lesson.id, "topic": f.lesson.topic, "teacher": f.lesson.teacher.full_name, "date": f.lesson.date},
        }
        for f in rows
    ]
