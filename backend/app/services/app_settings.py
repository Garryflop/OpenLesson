"""Business rules configurable at runtime: the methodologist sets the deadlines, the administrator sets everything."""

from typing import Any

from sqlalchemy.orm import Session

from app import clock
from app.models import AppSetting

ANNUL_POLICIES = ("auto", "admin_confirm", "grace")
# auto: chosen by the lesson date, classic: brand colours without a season
POSTER_THEMES = ("auto", "classic", "autumn", "winter", "new_year", "spring", "nauryz")

# The methodologist owns the calendar of the open lessons; every other setting needs the administrator.
METHODIST_KEYS = frozenset({
    "pre_reminder_days", "reminder_days", "deadline_days", "deadline_time", "poster_days", "feedback_days",
    "feedback_reminder_days", "ack_reminder_days", "poster_theme",
})
DAY_LISTS = ("feedback_reminder_days", "ack_reminder_days")

DEFAULTS: dict[str, Any] = {
    # Модуль 2–3: напоминания и контроль сроков
    "pre_reminder_days": 10,  # предварительное напоминание о загрузке документов
    "reminder_days": 7,  # уведомление преподавателю
    "deadline_days": 7,  # материалы обязательны не позднее чем за N дней
    "deadline_time": "18:00",  # время дедлайна в день X
    "annul_policy": "auto",  # auto | admin_confirm | grace
    "grace_hours": 48,  # дополнительный срок для политики grace
    # Модуль 4: постер
    "poster_days": 3,
    "poster_primary_color": "#12344F",
    "poster_accent_color": "#2E9DCA",
    "poster_logo": None,  # загруженный логотип в storage/branding (по умолчанию — официальный логотип AITU)
    "university_name": "Astana IT University",
    "poster_language": "ru",  # ru | kk | en
    "poster_theme": "auto",  # one of POSTER_THEMES
    # Модуль 5–6: посещение и обратная связь
    # Основной способ (п. 7.1 ТЗ): методист вносит посетителей по явочному листу.
    # QR-регистрация (п. 7.2) — дополнительная функция, по умолчанию выключена.
    "qr_checkin_enabled": False,
    "checkin_before_minutes": 30,
    "checkin_after_minutes": 120,
    "feedback_days": 3,
    "feedback_reminder_days": [1, 2],
    "ack_reminder_days": [3, 7],  # days after the reviews were sent, until the teacher acknowledges them
    # Почта
    "mailing_enabled": True,
}


def is_day_list(value: Any) -> bool:
    """One to five different whole days in ascending order, e.g. ``[3, 7]``."""
    return (
        isinstance(value, list)
        and 1 <= len(value) <= 5
        and all(type(d) is int and 1 <= d <= 60 for d in value)
        and value == sorted(set(value))
    )


def get_all(db: Session) -> dict[str, Any]:
    values = dict(DEFAULTS)
    for row in db.query(AppSetting).all():
        values[row.key] = row.value
    values["demo_clock_offset_minutes"] = clock.get_offset_minutes()
    return values


def get(db: Session, key: str) -> Any:
    row = db.get(AppSetting, key)
    return row.value if row is not None else DEFAULTS.get(key)


def set_many(db: Session, data: dict[str, Any]) -> None:
    for key, value in data.items():
        if key not in DEFAULTS and key != "demo_clock_offset_minutes":
            continue
        row = db.get(AppSetting, key)
        if row is None:
            db.add(AppSetting(key=key, value=value))
        else:
            row.value = value
    db.commit()


def load_clock(db: Session) -> None:
    row = db.get(AppSetting, "demo_clock_offset_minutes")
    clock.set_offset(int(row.value) if row and row.value else 0)
