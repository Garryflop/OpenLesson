from datetime import date

import pytest

from app.services.poster import theme_for


@pytest.mark.parametrize(
    ("lesson_date", "expected_theme"),
    [
        (date(2027, 2, 28), "winter"),
        (date(2027, 3, 1), "spring"),
        (date(2027, 3, 13), "spring"),
        (date(2027, 3, 14), "nauryz"),
        (date(2027, 3, 25), "nauryz"),
        (date(2027, 3, 26), "spring"),
        (date(2027, 5, 31), "spring"),
        (date(2027, 6, 1), "classic"),
        (date(2027, 8, 31), "classic"),
        (date(2027, 9, 1), "autumn"),
        (date(2027, 11, 30), "autumn"),
        (date(2027, 12, 1), "winter"),
        (date(2027, 12, 14), "winter"),
        (date(2027, 12, 15), "new_year"),
        (date(2027, 12, 31), "new_year"),
        (date(2028, 1, 1), "new_year"),
        (date(2028, 1, 10), "new_year"),
        (date(2028, 1, 11), "winter"),
        (date(2028, 2, 29), "winter"),
        (date(2028, 3, 1), "spring"),
    ],
)
def test_theme_on_calendar_boundaries(lesson_date, expected_theme):
    assert theme_for(lesson_date) == expected_theme
